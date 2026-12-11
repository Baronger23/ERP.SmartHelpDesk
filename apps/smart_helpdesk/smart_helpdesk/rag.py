"""Versioned, permission-filtered lexical/vector retrieval on MariaDB.

Embeddings are real Titan vectors. The bounded local index is stored in Frappe
records, not a pretend vector service. Each query rechecks live source status.
"""
import hashlib
import json
import math
import re
import shutil
import subprocess
import tempfile
from collections import Counter
from contextlib import closing
from pathlib import Path

import boto3
import frappe
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from frappe.utils import get_datetime, now_datetime, strip_html

from smart_helpdesk.agent_storage import insert, save
from smart_helpdesk.agent_guard import contains_control_instruction
from smart_helpdesk.core import data, digest, read, scope
from smart_helpdesk.security import roles
from smart_helpdesk import ai_governance

PARSER_VERSION = "shd-layout-v1"
DEFAULT_EMBEDDING_MODEL = "amazon.titan-embed-text-v2:0"
DIMENSIONS = 512
MAX_PAGES = 40
MAX_CHUNKS = 64


def reviewer():
    if frappe.session.user == "Administrator":
        return
    if not roles() & {"AIS Service Manager", "AIS Knowledge Reviewer"}:
        frappe.throw("Knowledge reviewer required", frappe.PermissionError)


def client(read_timeout=30, settings=None):
    from smart_helpdesk.tenant_boundary import require_ai_enabled
    require_ai_enabled()
    conf = (settings or ai_governance.admit())["conf"]
    kwargs = {"region_name": conf.get("shd_bedrock_region"),
              "config": Config(connect_timeout=2, read_timeout=read_timeout, retries={"total_max_attempts": 1})}
    access, secret = conf.get("shd_bedrock_access_key_id"), conf.get("shd_bedrock_secret_access_key")
    if bool(access) != bool(secret):
        raise ValueError("EMBEDDING_NOT_CONFIGURED")
    if access:
        kwargs.update(aws_access_key_id=access, aws_secret_access_key=secret)
        if conf.get("shd_bedrock_session_token"):
            kwargs["aws_session_token"] = conf.shd_bedrock_session_token
    return boto3.Session().client("bedrock-runtime", **kwargs)


def embed(text, model=None, read_timeout=30, *, before_dispatch=None):
    settings = ai_governance.admit()
    model = model or settings["conf"].get("shd_embedding_model") or DEFAULT_EMBEDDING_MODEL
    if not isinstance(text, str) or not text.strip() or len(text) > 12000:
        raise ValueError("EMBEDDING_INPUT_INVALID")
    payload = {"modelId": model, "inputText": ai_governance.scrub(text, settings["conf"]), "dimensions": DIMENSIONS, "normalize": True}
    def invoke(current):
        with closing(client(min(read_timeout, current["limits"]["timeout_seconds"]), settings=current)) as bedrock:
            response = bedrock.invoke_model(modelId=model, contentType="application/json", accept="application/json",
                body=json.dumps({k:v for k,v in payload.items() if k!="modelId"}))
            body = response["body"]
            try:
                return json.loads(body.read())
            finally:
                body.close()
    try:
        result = ai_governance.call("Embedding", payload, invoke, expected_policy=settings["hash"], before_dispatch=before_dispatch, timeout=read_timeout)
    except ClientError as error:
        code = error.response.get("Error", {}).get("Code")
        raise ValueError("EMBEDDING_AUTH_FAILED" if code in {"AccessDeniedException", "UnrecognizedClientException", "ExpiredTokenException", "InvalidSignatureException"}
                         else "EMBEDDING_UNAVAILABLE") from None
    except BotoCoreError:
        raise ValueError("EMBEDDING_UNAVAILABLE") from None
    usage=frappe.flags.shd_embedding_usage
    if isinstance(usage,list):
        count = result.get("inputTextTokenCount")
        if type(count) is int and 0 <= count <= 1000000000:
            usage.append(count)
        else:
            frappe.flags.shd_embedding_usage_unknown = True
    vector = result.get("embedding")
    if not isinstance(vector, list) or len(vector) != DIMENSIONS or not all(type(x) in (float, int) and math.isfinite(x) for x in vector):
        raise ValueError("EMBEDDING_INVALID_OUTPUT")
    return vector


def _file(knowledge, file_id):
    if not file_id:
        return None
    doc = frappe.get_doc("File", file_id)
    if not doc.is_private or (doc.attached_to_doctype, doc.attached_to_name) != ("SHD Knowledge", knowledge.name):
        frappe.throw("Source file must be private and attached to this knowledge version", frappe.PermissionError)
    doc.check_permission("read")
    path = Path(doc.get_full_path()).resolve()
    if not path.is_relative_to(Path(frappe.get_site_path("private", "files")).resolve()) or path.suffix.lower() not in {".pdf", ".txt", ".md"}:
        frappe.throw("Only private PDF/TXT/MD source files are supported")
    if path.stat().st_size > 10 * 1024 * 1024:
        frappe.throw("Source file exceeds 10 MiB")
    return path


def source_hash(doc, file_id):
    path = _file(doc, file_id)
    return digest({"scope": scope(doc), "model": doc.model, "version": doc.document_version,
        "effective_from": str(doc.effective_from), "effective_until": str(doc.effective_until),
        "content": doc.content, "facts": data(doc.get("facts")) or [],
        "file_hash": hashlib.sha256(path.read_bytes()).hexdigest() if path else None,
        "parser": PARSER_VERSION, "dimensions": DIMENSIONS})


def parse_pages(doc, file_id=None):
    path = _file(doc, file_id)
    if not path:
        return [(1, strip_html(doc.content or "").strip())]
    if path.suffix.lower() != ".pdf":
        return [(1, path.read_text(encoding="utf-8-sig"))]
    from pypdf import PdfReader
    pdf = PdfReader(path)
    if pdf.is_encrypted or len(pdf.pages) > MAX_PAGES:
        raise ValueError("DOCUMENT_LIMIT_OR_ENCRYPTED")
    pages = []
    for number, page in enumerate(pdf.pages, 1):
        text = page.extract_text(extraction_mode="layout") or ""
        if len(text.strip()) < 30:
            if not shutil.which("pdftoppm") or not shutil.which("tesseract"):
                raise ValueError("OCR_NOT_INSTALLED")
            with tempfile.TemporaryDirectory(prefix="shd-ocr-") as temporary:
                output = str(Path(temporary)/"page")
                subprocess.run(["pdftoppm", "-f", str(number), "-l", str(number), "-singlefile", "-scale-to", "1800", "-png", str(path), output],
                               check=True, timeout=30, capture_output=True)
                result = subprocess.run(["tesseract", output+".png", "stdout", "-l", "vie+eng"], check=True, timeout=30, capture_output=True, text=True)
                text = result.stdout
        if not text.strip():
            raise ValueError("OCR_EMPTY_PAGE")
        pages.append((number, text.strip()))
    return pages


def chunks(pages):
    """Keep line/table rows together; never silently truncate a long source."""
    result = []
    for page, text in pages:
        buffer = []
        size = 0
        for line in text.splitlines():
            if len(line) > 3000:
                raise ValueError("SOURCE_ROW_REQUIRES_REVIEW")
            if size + len(line) > 1400 and buffer:
                result.append((page, "\n".join(buffer).strip()))
                buffer, size = [], 0
            buffer.append(line)
            size += len(line) + 1
        if buffer and "\n".join(buffer).strip():
            result.append((page, "\n".join(buffer).strip()))
    if not result or len(result) > MAX_CHUNKS:
        raise ValueError("DOCUMENT_CHUNK_LIMIT")
    return result


@frappe.whitelist(methods=["POST"])
def ingest(knowledge, file_id=None):
    from smart_helpdesk.tenant_boundary import require_ai_enabled
    require_ai_enabled()
    with frappe.cache.lock(frappe.cache.make_key("shd-rag-ingest:"+digest(knowledge)), timeout=30, blocking_timeout=5):
        frappe.db.commit()
        result = _ingest(knowledge, file_id)
        frappe.db.commit()
        return result


def _ingest(knowledge, file_id=None):
    from smart_helpdesk.tenant_boundary import require_ai_enabled
    require_ai_enabled()
    reviewer()
    doc = read("SHD Knowledge", knowledge, "operate")
    if doc.status not in {"Draft", "Published"}:
        frappe.throw("Only a draft or current published source may be indexed")
    active=frappe.db.get_value("SHD Knowledge Generation",{"knowledge":knowledge,"status":"Active"},["name","source_file"],as_dict=True)
    if doc.status=="Published" and active and file_id!=active.source_file:
        frappe.throw("Create a new knowledge version before changing the published source file")
    model = ai_governance.policy()["conf"].get("shd_embedding_model") or DEFAULT_EMBEDDING_MODEL
    fingerprint = source_hash(doc, file_id)
    existing = frappe.db.get_value("SHD Knowledge Generation", {"knowledge": knowledge, "source_hash": fingerprint, "embedding_model": model})
    if existing:
        gen = frappe.get_doc("SHD Knowledge Generation", existing)
        if gen.status in {"Ready", "Active"}:
            return {"generation": gen.name, "status": gen.status, "chunk_count": gen.chunk_count}
        save(gen, {"status": "Staging", "error_code": None, "actor":frappe.session.user,
            "details":{**(data(gen.details) or {}),"rebuild_by":frappe.session.user,"rebuild_at":str(now_datetime())}})
    else:
        gen = insert("SHD Knowledge Generation", scope(doc), {"knowledge": knowledge, "actor": frappe.session.user,
            "status": "Staging", "source_revision": doc.revision, "source_hash": fingerprint, "source_file": file_id,
            "embedding_model": model, "dimensions": DIMENSIONS, "parser_version": PARSER_VERSION,
            "details":{"tenant_namespace":ai_governance.namespace()}})
    frappe.enqueue("smart_helpdesk.rag.build_generation", queue="long", enqueue_after_commit=True, generation=gen.name,
                   tenant_namespace=ai_governance.namespace(),job_id="shd-rag:"+gen.name, timeout=600)
    return {"generation": gen.name, "status": gen.status}


def build_generation(generation, tenant_namespace=None):
    from smart_helpdesk.tenant_boundary import require_ai_enabled
    require_ai_enabled()
    if tenant_namespace is not None and tenant_namespace != ai_governance.namespace():
        raise ValueError("AI_CONTEXT_MISMATCH")
    # Redis excludes duplicate workers; stable chunk keys permit retry after loss.
    lock=frappe.cache.lock(frappe.cache.make_key("shd-rag-build:"+generation),timeout=660,blocking_timeout=1)
    if not lock.acquire(blocking=True):
        return
    try:
        _build_generation(generation)
    finally:
        lock.release()


def _build_generation(generation):
    gen = frappe.get_doc("SHD Knowledge Generation", generation)
    if gen.status != "Staging":
        return  # Late/replayed jobs cannot revive retired or superseded indexes.
    previous = frappe.session.user
    try:
        frappe.set_user(gen.actor)
        reviewer()
        if (data(gen.details) or {}).get("tenant_namespace") not in (None, ai_governance.namespace()):
            raise ValueError("AI_CONTEXT_MISMATCH")
        if gen.embedding_model != (ai_governance.policy()["conf"].get("shd_embedding_model") or DEFAULT_EMBEDDING_MODEL):
            raise ValueError("EMBEDDING_PROFILE_CHANGED")
        doc = read("SHD Knowledge", gen.knowledge, "operate")
        if doc.status not in {"Draft","Published"} or source_hash(doc, gen.source_file) != gen.source_hash:
            raise ValueError("SOURCE_CHANGED")
        if gen.status in {"Ready", "Active"}:
            return
        pages = parse_pages(doc, gen.source_file)
        # Check whole pages before splitting or sending any text to Titan.
        if any(contains_control_instruction(text) for _, text in pages):
            raise ValueError("SOURCE_CONTROL_INSTRUCTION")
        rows = chunks(pages)
        for ordinal, (page, text) in enumerate(rows):
            reviewer()
            read("SHD Knowledge", doc.name, "operate")
            key = digest({"generation": generation, "ordinal": ordinal})
            if not frappe.db.exists("SHD Knowledge Chunk", {"chunk_key": key}):
                def recheck():
                    reviewer()
                    if frappe.db.get_value("SHD Knowledge Generation", generation, "status") != "Staging":
                        raise ValueError("INDEX_WITHDRAWN")
                    current = read("SHD Knowledge", doc.name, "operate")
                    if current.status not in {"Draft", "Published"} or source_hash(current, gen.source_file) != gen.source_hash:
                        raise ValueError("SOURCE_CHANGED")
                vector = embed(text, gen.embedding_model, before_dispatch=recheck)
                if frappe.db.get_value("SHD Knowledge Generation", generation, "status") == "Retired":
                    return
                insert("SHD Knowledge Chunk", scope(doc), {"knowledge": doc.name, "generation": generation,
                    "chunk_key": key, "page": page, "section": f"Trang {page}, đoạn {ordinal+1}", "text": text,
                    "text_hash": digest(text), "embedding": vector, "status": "Indexed"})
            save(gen, {"chunk_count": ordinal+1})
            frappe.db.commit()
        current = read("SHD Knowledge", doc.name, "operate")
        if source_hash(current, gen.source_file) != gen.source_hash:
            raise ValueError("SOURCE_CHANGED")
        save(gen, {"status": "Ready", "error_code": None})
        frappe.db.commit()
    except Exception as error:
        frappe.db.rollback()
        gen = frappe.get_doc("SHD Knowledge Generation", generation)
        if gen.status == "Retired":
            return
        save(gen, {"status": "Quarantined", "error_code": str(error) if isinstance(error, ValueError) else "SOURCE_PROCESSING_FAILED"})
        frappe.db.commit()
    finally:
        frappe.set_user(previous)


@frappe.whitelist(methods=["POST"])
def publish(generation):
    from smart_helpdesk.tenant_boundary import require_ai_enabled
    require_ai_enabled()
    reviewer()
    parent = frappe.db.get_value("SHD Knowledge Generation", generation, "knowledge")
    doc = frappe.get_doc("SHD Knowledge", parent, for_update=True)
    gen = frappe.get_doc("SHD Knowledge Generation", generation, for_update=True)
    from smart_helpdesk.security import require
    require(doc, "operate")
    if gen.embedding_model != (ai_governance.policy()["conf"].get("shd_embedding_model") or DEFAULT_EMBEDDING_MODEL):
        raise ValueError("EMBEDDING_PROFILE_CHANGED")
    if (gen.status not in {"Ready", "Superseded", "Active"} or not gen.chunk_count
            or frappe.db.count("SHD Knowledge Chunk", {"generation":gen.name}) != gen.chunk_count
            or source_hash(doc, gen.source_file) != gen.source_hash):
        frappe.throw("A complete, unchanged Ready generation is required")
    if doc.status == "Draft":
        from smart_helpdesk.api import execute
        execute("activate", {"record_type": "SHD Knowledge", "name": doc.name}, "rag-publish:"+gen.name)
        doc.reload()
    if doc.status != "Published" or not get_datetime(doc.effective_from) <= now_datetime() < get_datetime(doc.effective_until):
        frappe.throw("Source is revoked or outside its effective period")
    if gen.status == "Active" and gen.source_revision == doc.revision:
        return {"generation":gen.name, "status":"Active", "chunk_count":gen.chunk_count}
    for old in frappe.get_all("SHD Knowledge Generation", filters={"knowledge": doc.name, "status": "Active"}, pluck="name"):
        if old != gen.name:
            save(frappe.get_doc("SHD Knowledge Generation", old), {"status": "Superseded"})
    save(gen, {"status": "Active", "source_revision": doc.revision,
               "published_by": frappe.session.user, "activated_at": now_datetime()})
    return {"generation": gen.name, "status": "Active", "chunk_count": gen.chunk_count}


def terms(text):
    return re.findall(r"[\w]+(?:[-.][\w]+)*", text.casefold(), flags=re.UNICODE)


def retrieve(equipment, query, limit=5):
    from smart_helpdesk.tenant_boundary import require_ai_enabled
    from smart_helpdesk.security import require
    require_ai_enabled()
    require(equipment, "read")
    if type(limit) is not int or not 1 <= limit <= 10:
        raise ValueError("RETRIEVAL_LIMIT_INVALID")
    now = now_datetime()
    sources = frappe.get_list("SHD Knowledge", filters={"company": equipment.company, "customer": equipment.customer,
        "model": equipment.model, "status": "Published", "effective_from": ["<=", now], "effective_until": [">", now]},
        fields=["name", "site", "revision", "document_version", "source_reference", "facts"], limit_page_length=200)
    sources = [doc for doc in sources if not doc.site or doc.site == equipment.site]
    catalog = {doc.name: doc for doc in sources}
    if not catalog:
        return {"hits": [], "conflicts": [], "mode": "hybrid", "limited": False}
    generations = frappe.get_list("SHD Knowledge Generation", filters={"knowledge": ["in", list(catalog)], "status": "Active"},
        fields=["name", "knowledge", "source_revision", "source_hash", "source_file", "embedding_model", "parser_version", "dimensions"], limit_page_length=200)
    model = ai_governance.policy()["conf"].get("shd_embedding_model") or DEFAULT_EMBEDDING_MODEL
    eligible = {g.name:g for g in generations if g.source_revision == catalog[g.knowledge].revision and g.embedding_model == model
        and g.parser_version == PARSER_VERSION and g.dimensions == DIMENSIONS}
    if not eligible:
        return {"hits": [], "conflicts": [], "mode": "hybrid", "limited": False, "missing": "NO_ACTIVE_INDEX"}
    rows = frappe.get_list("SHD Knowledge Chunk", filters={"generation": ["in", list(eligible)]},
        fields=["name", "knowledge", "generation", "page", "section", "text", "text_hash", "embedding"], limit_page_length=501)
    limited = len(rows) > 500 or len(sources) >= 200
    rows = rows[:500]
    vector = embed(query, model, read_timeout=5)
    query_terms = terms(query)
    token_lists = [terms(row.text) for row in rows]
    average = sum(map(len, token_lists))/max(1,len(rows))
    frequency = Counter(term for tokens in token_lists for term in set(tokens))
    lexical, semantic = {}, {}
    for row, tokens in zip(rows, token_lists):
        counts = Counter(tokens)
        lexical[row.name] = sum(math.log(1+(len(rows)-frequency[t]+.5)/(frequency[t]+.5))*
            counts[t]*2.2/(counts[t]+1.2*(.25+.75*len(tokens)/max(1,average))) for t in query_terms if counts[t])
        stored = data(row.embedding)
        if len(stored) != DIMENSIONS:
            raise ValueError("INDEX_VECTOR_INVALID")
        denominator = math.sqrt(sum(x*x for x in vector)*sum(x*x for x in stored))
        semantic[row.name] = sum(a*b for a,b in zip(vector,stored))/denominator if denominator else 0
    ranks = {key: {} for key in ("lexical", "semantic")}
    for key, scores in (("lexical", lexical), ("semantic", semantic)):
        ranks[key] = {name: rank for rank,(name,score) in enumerate(sorted(scores.items(),key=lambda r:r[1],reverse=True),1) if score>0}
    ranked = sorted((row for row in rows if any(row.name in ranks[key] for key in ranks)),
        key=lambda row: sum(1/(60+ranks[key][row.name]) for key in ranks if row.name in ranks[key]), reverse=True)
    assertions = {}
    for doc in catalog.values():
        for fact in data(doc.facts) or []:
            if isinstance(fact,dict) and fact.get("key") and "value" in fact:
                assertions.setdefault((fact["key"],fact.get("unit","")), {}).setdefault(str(fact["value"]), []).append(doc.name)
    conflicts = [{"fact":key[0], "unit":key[1], "sources":values} for key,values in assertions.items() if len(values)>1]
    hits = []
    checked = {}
    for row in ranked:
        if len(hits) >= limit:
            break
        if row.generation not in checked:
            try:
                current = read("SHD Knowledge", row.knowledge)
                gen = read("SHD Knowledge Generation", row.generation)
                checked[row.generation] = (gen.status == "Active" and current.status == "Published"
                    and gen.source_revision == current.revision and source_hash(current, gen.source_file) == gen.source_hash)
            except frappe.PermissionError:
                checked[row.generation] = False
        if not checked[row.generation]:
            continue
        if row.text_hash != digest(row.text):
            raise ValueError("INDEX_INTEGRITY_CHANGED")
        doc = catalog[row.knowledge]
        hits.append({"source_id": row.name, "doctype": "SHD Knowledge Chunk", "revision": doc.revision,
            "knowledge": row.knowledge, "generation": row.generation, "document_version": doc.document_version,
            "source_reference": doc.source_reference, "page": row.page, "section": row.section, "text": row.text,
            "content_hash": row.text_hash, "source_hash": eligible[row.generation].source_hash,
            "lexical_score": lexical[row.name], "semantic_score": semantic[row.name]})
    return {"hits": hits, "conflicts": conflicts, "limited": limited, "mode": "hybrid-bm25-titan-rrf-v1",
            "catalog_version": digest({k:v.revision for k,v in catalog.items()}), "index_generation": digest(sorted(eligible))}


@frappe.whitelist(methods=["POST"])
def retire_index(generation, reason):
    """Withdraw a derived index; retain source/chunks and their audit history."""
    reviewer()
    if not isinstance(reason,str) or not 1 <= len(reason.strip()) <= 1000:
        frappe.throw("Explicit retirement reason required")
    parent = frappe.db.get_value("SHD Knowledge Generation", generation, "knowledge")
    doc = frappe.get_doc("SHD Knowledge", parent, for_update=True)
    from smart_helpdesk.security import require
    require(doc, "operate")
    gen = frappe.get_doc("SHD Knowledge Generation", generation, for_update=True)
    save(gen, {"status":"Retired", "details":{**(data(gen.details) or {}),"retired_by":frappe.session.user,
        "retired_at":str(now_datetime()),"retire_reason":reason.strip()}})
    return {"generation":gen.name, "status":"Retired"}
