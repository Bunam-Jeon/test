"""FORM — 문의 폼 (F-FORM-001 ~ 003). 기대값은 docs/FEATURE_CHECKLIST.md 5-F의 표다."""

from django.core import mail

from . import factories as fa
from .fixtures import SeedCase, TreeCase
from .helpers import html as h
from .helpers.cases import Case, run_cases
from .helpers.compat import FormSubmission
from .helpers.features import feature

URL = "/contact-us/"
GOOD = fa.VALID_FORM_POST


def fields(s):
    """[(라벨, 필수 별표 여부, 입력 종류)]"""
    out = []
    for w in s.select(".fieldWrapper"):
        control = w.select_one("input, textarea, select")
        kind = control.name if control.name != "input" else control.get("type")
        out.append((h.text(w.label), w.select_one(".required") is not None, kind))
    return out


def errors(s):
    return h.texts(s.select("[role=alert]"))


class FormSeedTests(SeedCase):

    # 기능: 문의 폼 표시 · F-FORM-001 · T-FORM-001-FUNC-001
    @feature("F-FORM-001")
    def test_form_of_seed_site(self):
        self.assertEqual(fields(h.soup(self.get(URL))), [
            ("Subject", True, "text"), ("Your Name", True, "text"), ("Your Email", True, "email"),
            ("Purpose", True, "select"), ("Body", True, "textarea")])

    # 기능: 제출 성공 · F-FORM-003 · T-FORM-003-FUNC-001
    @feature("F-FORM-003")
    def test_submit_to_seed_form(self):
        before = FormSubmission.objects.count()
        r = self.client.post(URL, GOOD)
        self.assertEqual(r.status_code, 200)
        self.assertIn("Thanks! We've received your message and will get back to you shortly.",
                      h.text(h.soup(r).select_one(".form-page-thanks")))
        self.assertEqual(FormSubmission.objects.count(), before + 1)       # 초기 데이터의 기존 제출 1건 + 1
        self.assertEqual(len(mail.outbox), 1)
        m = mail.outbox[0]
        self.assertEqual((m.subject, m.from_email, m.to), ("Contact message from Wagtail Demo site",
                                                          "you@example.com", ["us@example.com"]))
        self.assertEqual(m.body.splitlines(), [
            "Subject: Hi", "Your Name: Kim", "Your Email: kim@example.com", "Purpose: Question", "Body: Hello there"])


class FormTreeTests(TreeCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        fa.configure_form(cls.tree.form)

    # 기능: 문의 폼 표시 (항목 변형) · F-FORM-001 · T-FORM-001-FUNC-002
    @feature("F-FORM-001")
    def test_form_field_variants(self):
        def body(c):
            fa.configure_form(self.tree.form, fields=c.given["fields"])
            self.assertEqual(fields(h.soup(self.get(URL))), c.expect["fields"])

        cases = [
            Case("optional", "M", {"fields": [dict(label="Note", field_type="singleline", required=False)]},
                 {"fields": [("Note", False, "text")]}, "필수가 아니면 별표가 없다"),
            Case("none", "M", {"fields": []}, {"fields": []}, "항목 0개: 제출 버튼만"),
            Case("order", "N", {"fields": [dict(label="B", field_type="singleline", required=True),
                                           dict(label="A", field_type="multiline", required=True)]},
                 {"fields": [("B", True, "text"), ("A", True, "textarea")]}, "편집한 순서대로"),
        ]
        run_cases(self, cases, body)

    # 기능: 입력 오류 처리 · F-FORM-002 · T-FORM-002-FUNC-001
    @feature("F-FORM-002")
    def test_invalid_submissions_are_rejected(self):
        required = "This field is required."
        cases = [
            Case("all-empty", "M", {"post": {}}, {"errors": [required]}, "전부 누락"),
            Case("subject-missing", "M", {"omit": "subject"}, {"errors": [required]}, "제목 누락"),
            Case("name-missing", "M", {"omit": "your_name"}, {"errors": []}, "제목이 아닌 항목 누락: 오류 문구가 없다", "S-03"),
            Case("email-missing", "M", {"omit": "your_email"}, {"errors": []}, "이메일 누락: 오류 문구가 없다", "S-03"),
            Case("purpose-missing", "M", {"omit": "purpose"}, {"errors": []}, "선택지 누락: 오류 문구가 없다", "S-03"),
            Case("body-missing", "M", {"omit": "body"}, {"errors": []}, "본문 누락: 오류 문구가 없다", "S-03"),
            Case("subject-blank", "E", {"set": {"subject": " "}}, {"errors": [required]}, "공백만"),
            Case("bad-email", "E", {"set": {"your_email": "not-an-email"}}, {"errors": []}, "형식 오류: 오류 문구가 없다", "S-03"),
            Case("bad-purpose", "E", {"set": {"purpose": "Spam"}}, {"errors": []}, "선택지 밖의 값: 오류 문구가 없다", "S-03"),
            Case("subject-300", "B+", {"set": {"subject": "y" * 300}},
                 {"errors": ["Ensure this value has at most 255 characters (it has 300)."]}, "한도 255 초과"),
            Case("subject-256", "B+", {"set": {"subject": "y" * 256}},
                 {"errors": ["Ensure this value has at most 255 characters (it has 256)."]}, "한도 +1"),
        ]

        def body(c):
            post = dict(c.given.get("post", GOOD))
            post.pop(c.given.get("omit"), None)
            post.update(c.given.get("set", {}))
            before = FormSubmission.objects.count()
            r = self.client.post(URL, post)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(errors(h.soup(r)), c.expect["errors"])
            self.assertEqual(FormSubmission.objects.count(), before)    # 저장 안 함
            self.assertEqual(mail.outbox, [])                           # 메일 안 보냄
        run_cases(self, cases, body)

    # 기능: 입력 오류 처리 (한도 경계) · F-FORM-002 · T-FORM-002-FUNC-002
    @feature("F-FORM-002")
    def test_subject_length_limit_is_255(self):
        cases = [
            Case("subject-255", "B-", {"n": 255}, {"saved": 1}, "한도(255자)는 받는다"),
            Case("subject-256", "B+", {"n": 256}, {"saved": 0}, "한도 +1은 거절"),
        ]

        def body(c):
            r = self.client.post(URL, {**GOOD, "subject": "y" * c.given["n"]})
            self.assertEqual(r.status_code, 200)
            self.assertEqual(FormSubmission.objects.count(), c.expect["saved"])
        run_cases(self, cases, body)

    # 기능: 제출 성공 · F-FORM-003 · T-FORM-003-FUNC-002
    @feature("F-FORM-003")
    def test_successful_submissions(self):
        def body(c):
            fa.configure_form(self.tree.form, to_address=c.given.get("to", "us@example.com"))
            for _ in range(c.given.get("times", 1)):
                r = self.client.post(URL, {**GOOD, **c.given.get("set", {})})
                self.assertEqual(r.status_code, 200)
                self.assertIn("Thanks! We have your message.", h.text(h.soup(r).select_one(".form-page-thanks")))
            self.assertEqual(FormSubmission.objects.count(), c.expect["saved"])
            self.assertEqual(len(mail.outbox), c.expect["mails"])
            if "saved_data" in c.expect:
                # 올리기 단계 4: form_data가 문자열 JSON에서 JSONField(dict)로 바뀌어 loads 없이 비교한다(저장 내용은 같다, 사용자 승인)
                self.assertEqual(FormSubmission.objects.get().form_data, c.expect["saved_data"])

        cases = [
            Case("normal", "N", {}, {"saved": 1, "mails": 1, "saved_data": GOOD}, "대표값: 저장 +1 · 메일 +1"),
            Case("body-20000", "B", {"set": {"body": "x" * 20000}}, {"saved": 1, "mails": 1}, "길이 제한 없는 항목의 큰 값"),
            Case("no-recipient", "M", {"to": ""}, {"saved": 1, "mails": 0}, "받는 주소가 비면 저장만 하고 메일은 없다"),
            Case("twice", "N", {"times": 2}, {"saved": 2, "mails": 2}, "같은 값을 두 번 보내면 두 건(중복 막지 않음)"),
        ]
        run_cases(self, cases, body)

    # 기능: 제출 정합성 · F-FORM-003 · T-FORM-003-INT-001
    @feature("F-FORM-002", "F-FORM-003")
    def test_failure_leaves_no_trace_and_success_leaves_all(self):
        """실패는 저장 · 메일 · 감사 화면이 모두 없고, 성공은 셋 모두 있다 (C-05)."""
        bad = self.client.post(URL, {**GOOD, "subject": ""})
        self.assertEqual((FormSubmission.objects.count(), len(mail.outbox),
                          h.soup(bad).select_one(".form-page-thanks")), (0, 0, None))
        ok = self.client.post(URL, GOOD)
        self.assertEqual((FormSubmission.objects.count(), len(mail.outbox)), (1, 1))
        self.assertIsNotNone(h.soup(ok).select_one(".form-page-thanks"))
