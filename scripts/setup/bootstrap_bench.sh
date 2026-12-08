#!/usr/bin/env bash
# Dedicated Ubuntu/WSL development environment. Never run on a shared DB host.
set -euo pipefail
if [[ "$(id -u)" != 0 ]]; then
  echo 'Run the prerequisite phase as root in the dedicated Ubuntu distro.' >&2
  exit 1
fi
export DEBIAN_FRONTEND=noninteractive
if [[ "${1:-}" != --skip-apt ]]; then
  apt-get update -qq
  apt-get install -y -qq git curl ca-certificates build-essential pkg-config \
    redis-server mariadb-server mariadb-client libmariadb-dev libssl-dev libffi-dev \
    libjpeg-dev zlib1g-dev libldap2-dev libsasl2-dev libkrb5-dev libxml2-dev libxslt1-dev cron openssl
fi
id shd >/dev/null 2>&1 || useradd -m -s /bin/bash shd
if ! command -v uv >/dev/null; then
  curl --fail --location --silent --show-error https://astral.sh/uv/install.sh | UV_INSTALL_DIR=/usr/local/bin sh
fi
python3 - <<'PY'
import hashlib, json, pathlib, subprocess, tarfile, tempfile, urllib.request
if pathlib.Path('/usr/local/bin/node').exists():
    version = subprocess.check_output(['/usr/local/bin/node', '--version'], text=True).strip()
    if version.startswith('v24.'):
        raise SystemExit(0)
with urllib.request.urlopen('https://nodejs.org/dist/index.json', timeout=60) as response:
    version = next(r['version'] for r in json.load(response) if r['version'].startswith('v24.'))
filename = f'node-{version}-linux-x64.tar.xz'
base = f'https://nodejs.org/dist/{version}/'
with urllib.request.urlopen(base+'SHASUMS256.txt', timeout=60) as response:
    checksums = dict((line.split()[1], line.split()[0]) for line in response.read().decode().splitlines())
with tempfile.TemporaryDirectory(prefix='shd-node-') as tmp:
    archive = pathlib.Path(tmp)/filename
    urllib.request.urlretrieve(base+filename, archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != checksums[filename]:
        raise SystemExit('Node checksum mismatch')
    destination = pathlib.Path('/opt/shd')
    destination.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive) as bundle:
        bundle.extractall(destination, filter='data')
    for name in ('node', 'npm', 'npx'):
        link = pathlib.Path('/usr/local/bin')/name
        if link.is_symlink():
            link.unlink()
        elif link.exists():
            raise SystemExit(f'Refusing to replace unrelated executable: {link}')
        link.symlink_to(destination/f'node-{version}-linux-x64/bin/{name}')
print('Installed checksum-verified Node', version)
PY
npm install --global yarn
task_node_prefix=$(npm prefix --global)
ln -sf "$task_node_prefix/bin/yarn" /usr/local/bin/yarn
ln -sf "$task_node_prefix/bin/yarnpkg" /usr/local/bin/yarnpkg
cat >/etc/mysql/mariadb.conf.d/99-shd.cnf <<'EOF'
[mysqld]
character-set-server = utf8mb4
collation-server = utf8mb4_unicode_ci
skip-character-set-client-handshake
EOF
service mariadb restart
service redis-server start
if [[ ! -f /home/shd/.shd-db-root ]]; then
  install -o shd -g shd -m 600 /dev/null /home/shd/.shd-db-root
  openssl rand -hex 24 >/home/shd/.shd-db-root
fi
task_db_password=$(cat /home/shd/.shd-db-root)
# Dedicated local superuser for Bench. Native root socket authentication remains intact.
mariadb <<SQL
CREATE USER IF NOT EXISTS 'shd_bench'@'localhost' IDENTIFIED BY '${task_db_password}';
ALTER USER 'shd_bench'@'localhost' IDENTIFIED BY '${task_db_password}';
GRANT ALL PRIVILEGES ON *.* TO 'shd_bench'@'localhost' WITH GRANT OPTION;
FLUSH PRIVILEGES;
SQL
unset task_db_password
runuser -u shd -- /usr/local/bin/uv python install 3.14
runuser -u shd -- /usr/local/bin/uv tool install --python 3.14 frappe-bench
echo 'Prerequisites ready. Bench DB username: shd_bench; password file: ~/.shd-db-root (private).'
echo 'Next, as shd: bench init --frappe-branch v16.33.1 --python "$(uv python find 3.14)" ~/frappe-bench'
echo 'Then: cd ~/frappe-bench && bench get-app --branch v16.34.2 erpnext'
