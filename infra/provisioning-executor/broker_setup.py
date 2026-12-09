"""Operator-only creation of a pool-scoped MariaDB provisioning principal."""
import hashlib
import json
import os
import pwd
import sys

import pymysql
from localio import atomic_json, owned

data = json.load(sys.stdin)
root, marker = owned(data["runtime"])
credentials = json.loads((root / "operator/demo-credentials.json").read_text())
username = "shdp2" + hashlib.sha256(marker["run_id"].encode()).hexdigest()[:8]
prefix = "shdp2_" + marker["run_id"].replace("-", "_") + "_"
allocator = "shdp2_allocator_" + hashlib.sha256(marker["run_id"].encode()).hexdigest()[:8]
procedure = "allocate_owned_site"
owner_hash = hashlib.sha256((str(root) + "|" + marker["repo"]).encode()).hexdigest()
connection = pymysql.connect(user="root", password=data["root_password"], unix_socket="/run/mysqld/mysqld.sock", autocommit=True)
try:
    with connection.cursor() as cursor:
        cursor.execute("SELECT SCHEMA_NAME FROM information_schema.SCHEMATA WHERE SCHEMA_NAME=%s", (allocator,))
        if cursor.fetchone():
            cursor.execute("SELECT owner_hash FROM `" + allocator + "`.`pool_owner`")
            if cursor.fetchone() != (owner_hash,): raise RuntimeError("OWNERSHIP_MISMATCH")
        else:
            cursor.execute("CREATE DATABASE `" + allocator + "`")
            cursor.execute("CREATE TABLE `" + allocator + "`.`pool_owner` (owner_hash CHAR(64) PRIMARY KEY)")
            cursor.execute("INSERT INTO `" + allocator + "`.`pool_owner` VALUES (%s)", (owner_hash,))
        cursor.execute("""CREATE TABLE IF NOT EXISTS `""" + allocator + """`.`allocated_resource` (
            binding_id CHAR(36) PRIMARY KEY, tenant_id CHAR(36) NOT NULL,
            db_name VARCHAR(64) NOT NULL UNIQUE, secret_hash CHAR(64) NOT NULL)""")
        # Reconcile only legacy synthetic resources with matching private binding,
        # generated identity and on-disk site ownership. Never adopt arbitrary DBs.
        migrated = []
        for path in (root / "broker/resources").glob("*.json"):
            item = json.loads(path.read_text())
            if not item.get("binding_id") or path.name != item["binding_id"] + ".json": continue
            expected = prefix + hashlib.sha256(item["binding_id"].encode()).hexdigest()[:16]
            config_path = root / "data/sites" / item["site_key"] / "site_config.json"
            if not config_path.exists(): continue
            config = json.loads(config_path.read_text())
            secret = json.loads((root / "broker/secrets" / (item["binding_id"] + ".json")).read_text())
            if item["db_name"] != expected or config.get("db_name") != expected or config.get("shd_platform_tenant") != item["tenant_id"] or config.get("db_password") != secret["db_password"]:
                raise RuntimeError("OWNERSHIP_MISMATCH")
            cursor.execute("INSERT IGNORE INTO `" + allocator + "`.`allocated_resource` VALUES (%s,%s,%s,%s)",
                (item["binding_id"], item["tenant_id"], expected, hashlib.sha256(secret["db_password"].encode()).hexdigest()))
            migrated.append(item["binding_id"])
        cursor.execute("DROP PROCEDURE IF EXISTS `" + allocator + "`.`" + procedure + "`")
        # This pool-specific definer routine exposes no arbitrary SQL, database
        # name, username or host. The executor receives EXECUTE only, and cannot
        # CREATE/ALTER/DROP other MariaDB users or grant itself privileges.
        cursor.execute(f"""CREATE DEFINER='root'@'localhost' PROCEDURE `{allocator}`.`{procedure}`
            (IN p_binding CHAR(36), IN p_tenant CHAR(36), IN p_password VARCHAR(128))
            SQL SECURITY DEFINER
            BEGIN
              DECLARE v_database VARCHAR(64);
              DECLARE v_lock VARCHAR(64);
              DECLARE v_tenant CHAR(36);
              DECLARE v_secret CHAR(64);
              DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN DO RELEASE_LOCK(v_lock); RESIGNAL; END;
              IF p_binding NOT REGEXP '^[0-9a-f]{{8}}-[0-9a-f]{{4}}-[0-9a-f]{{4}}-[0-9a-f]{{4}}-[0-9a-f]{{12}}$'
                 OR p_tenant NOT REGEXP '^[0-9a-f]{{8}}-[0-9a-f]{{4}}-[0-9a-f]{{4}}-[0-9a-f]{{4}}-[0-9a-f]{{12}}$'
                 OR CHAR_LENGTH(p_password)<32 OR p_password NOT REGEXP '^[A-Za-z0-9_-]+$'
              THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='INVALID_ALLOCATION'; END IF;
              SET v_database=CONCAT('{prefix}',LEFT(SHA2(p_binding,256),16));
              SET v_lock=CONCAT('shd-alloc-',v_database);
              IF COALESCE(GET_LOCK(v_lock,5),0)<>1 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='ALLOCATION_BUSY'; END IF;
              IF (EXISTS(SELECT 1 FROM information_schema.SCHEMATA WHERE SCHEMA_NAME=v_database)
                  OR EXISTS(SELECT 1 FROM mysql.user WHERE User=v_database AND Host='localhost'))
                 AND NOT EXISTS(SELECT 1 FROM `{allocator}`.allocated_resource WHERE binding_id=p_binding)
              THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='OWNERSHIP_MISMATCH'; END IF;
              INSERT INTO `{allocator}`.allocated_resource VALUES(p_binding,p_tenant,v_database,SHA2(p_password,256))
                 ON DUPLICATE KEY UPDATE binding_id=binding_id;
              SELECT tenant_id,secret_hash INTO v_tenant,v_secret FROM `{allocator}`.allocated_resource WHERE binding_id=p_binding;
              IF v_tenant<>p_tenant OR v_secret<>SHA2(p_password,256)
              THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='OWNERSHIP_MISMATCH'; END IF;
              COMMIT;
              SET @shd_statement=CONCAT('CREATE DATABASE IF NOT EXISTS `',v_database,'` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci');
              PREPARE shd_alloc FROM @shd_statement; EXECUTE shd_alloc; DEALLOCATE PREPARE shd_alloc;
              SET @shd_statement=CONCAT('CREATE USER IF NOT EXISTS ',QUOTE(v_database),'@',QUOTE('localhost'),' IDENTIFIED BY ',QUOTE(p_password));
              PREPARE shd_alloc FROM @shd_statement; EXECUTE shd_alloc; DEALLOCATE PREPARE shd_alloc;
              SET @shd_statement=CONCAT('GRANT ALL PRIVILEGES ON `',REPLACE(v_database,'_',CONCAT(CHAR(92),'_')),'`.* TO ',QUOTE(v_database),'@',QUOTE('localhost'));
              PREPARE shd_alloc FROM @shd_statement; EXECUTE shd_alloc; DEALLOCATE PREPARE shd_alloc;
              DO RELEASE_LOCK(v_lock);
            END""")
        cursor.execute("CREATE USER IF NOT EXISTS %s@'localhost' IDENTIFIED BY %s", (username, credentials["broker_password"]))
        cursor.execute("REVOKE ALL PRIVILEGES, GRANT OPTION FROM %s@'localhost'", (username,))
        cursor.execute("GRANT EXECUTE ON PROCEDURE `" + allocator + "`.`" + procedure + "` TO %s@'localhost'", (username,))
finally:
    connection.close()
path = root / "broker/db-broker.json"
atomic_json(path, {"username": username, "password": credentials["broker_password"], "db_prefix": prefix,
    "allocator_database": allocator, "procedure": procedure})
atomic_json(root / "broker/allocator-migration.json", {"binding_ids": migrated, "allocator_database": allocator, "execute_only": True})
if marker.get("identities"):
    uid = pwd.getpwnam(marker["identities"]["executor"]).pw_uid
    for item in (path, root / "broker/allocator-migration.json"): os.chown(item, uid, -1)
