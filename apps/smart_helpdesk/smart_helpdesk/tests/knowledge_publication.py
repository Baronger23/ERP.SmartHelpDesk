"""Pure publication-boundary checks; no site initialization or document writes."""
from datetime import datetime, timedelta
import unittest
from unittest.mock import patch

import frappe

from smart_helpdesk.security import _knowledge_read_allowed


class KnowledgePublication(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026,12,3,12)
        self.doc = frappe._dict(status="Published", effective_from=self.now-timedelta(days=1),
                                effective_until=self.now+timedelta(days=1))
        self.consumer = {"AIS Field Technician","Stock User"}
        time = patch("smart_helpdesk.security.now_datetime", return_value=self.now)
        time.start()
        self.addCleanup(time.stop)

    def test_consumer_reads_current_publication(self):
        self.assertTrue(_knowledge_read_allowed(self.doc,self.consumer))

    def test_customer_role_does_not_grant_internal_knowledge_access(self):
        self.assertFalse(_knowledge_read_allowed(self.doc, {"AIS Customer Portal"}))
        self.assertFalse(_knowledge_read_allowed(self.doc, {"System Manager"}))

    def test_consumer_cannot_read_draft_or_revoked(self):
        for status in ("Draft","Revoked","Cancelled",None):
            with self.subTest(status=status):
                self.doc.status=status
                self.assertFalse(_knowledge_read_allowed(self.doc,self.consumer))

    def test_future_publication_is_denied(self):
        self.doc.effective_from=self.now+timedelta(seconds=1)
        self.assertFalse(_knowledge_read_allowed(self.doc,self.consumer))

    def test_expired_publication_and_end_boundary_are_denied(self):
        for end in (self.now,self.now-timedelta(microseconds=1)):
            with self.subTest(end=end):
                self.doc.effective_until=end
                self.assertFalse(_knowledge_read_allowed(self.doc,self.consumer))

    def test_start_boundary_is_inclusive(self):
        self.doc.effective_from=self.now
        self.assertTrue(_knowledge_read_allowed(self.doc,self.consumer))

    def test_missing_or_invalid_dates_fail_closed(self):
        for field,value in (("effective_from",None),("effective_until",None),("effective_from","invalid")):
            doc=frappe._dict(self.doc)
            doc[field]=value
            with self.subTest(field=field,value=value):
                self.assertFalse(_knowledge_read_allowed(doc,self.consumer))

    def test_history_roles_can_read_publication_history_but_helper_does_not_grant_scope(self):
        self.doc.status="Revoked"
        self.doc.effective_until=self.now-timedelta(days=1)
        for role in ("AIS Knowledge Reviewer","AIS Service Manager"):
            with self.subTest(role=role):
                self.assertTrue(_knowledge_read_allowed(self.doc,{role}))

    def test_unrelated_native_roles_do_not_unlock_history(self):
        self.doc.status="Draft"
        self.assertFalse(_knowledge_read_allowed(self.doc,{"Stock User","Accounts User","Purchase Manager"}))
