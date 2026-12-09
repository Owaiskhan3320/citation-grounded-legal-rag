"""Exercise the Streamlit form without loading MiniLM or contacting Groq."""

import unittest
from unittest.mock import Mock, patch

import streamlit as st
from streamlit.testing.v1 import AppTest

from python_rag.conversation import CLARIFY, MAX_TURNS
from python_rag.retrieval import ROOT, corpus_snapshot


class GuideTests(unittest.TestCase):
    def setUp(self):
        records, _ = corpus_snapshot()
        self.records = records
        record = next(r for r in records if r["id"] == "ejagriti-case-search")
        self.summary = record["summary"]
        self.quote = record["passages"][0]["text"]
        self.search = self.enterContext(patch("python_rag.answer.search", return_value=[(record, 0.5)]))
        self.enterContext(patch("python_rag.retrieval.load_model", return_value=object()))
        self.enterContext(patch("python_rag.retrieval.build_index", return_value=(object(), records)))
        self.enterContext(patch.dict("os.environ", {"GROQ_API_KEY": "test-only", "CONSUMER_LAW_TRACE_ENABLED": "false"}))
        self.provider = self.enterContext(patch("python_rag.answer.groq_select", new=Mock()))
        self.app = AppTest.from_file(str(ROOT / "python_rag/guide_app.py"), default_timeout=20).run()

    def ask(self, question):
        self.app.chat_input[0].set_value(question).run()
        self.assertFalse(self.app.exception)

    def test_landing_page_omits_the_privacy_notice(self):
        self.assertFalse(self.app.exception)
        self.assertFalse(self.app.expander)
        self.assertEqual(self.app.main.markdown[0].value,
                         "Ask about consumer issues such as delayed refunds, misleading offers, hidden charges, "
                         "or filing a complaint. Answers are based on Indian consumer protection law and "
                         "e-commerce rules, with links to the relevant official sources.")
        captions = [caption.value for caption in self.app.caption]
        self.assertIn("Not legal advice.", captions)
        self.assertFalse(any("other personal details" in caption for caption in captions))

    def test_footer_keeps_reset_and_coverage_outside_the_scrolling_chat(self):
        self.assertFalse(self.app.main.button)
        self.assertFalse(self.app.sidebar.button)
        self.assertEqual([button.label for button in self.app.button], ["New chat"])
        self.assertNotIn("Not legal advice.", [caption.value for caption in self.app.main.caption])
        self.assertFalse(self.app.main.get("popover"))
        self.assertFalse(self.app.sidebar.get("popover"))
        coverage, = self.app.get("popover")
        self.assertEqual(coverage.proto.popover.label, "Sources and coverage")
        self.assertEqual(coverage.proto.popover.type, "tertiary")
        self.assertTrue(any("[Consumer Protection Act, 2019](https://" in m.value for m in coverage.markdown))

    def test_composer_is_pinned_below_chronological_chat(self):
        self.ask("Hello")
        self.ask("What can you answer?")
        self.assertEqual(len(self.app.chat_input), 1)
        self.assertFalse(self.app.main.chat_input)
        self.assertFalse(self.app.sidebar.chat_input)
        first, first_reply, second, second_reply = self.app.main.chat_message
        self.assertEqual(first.text[0].value, "Hello")
        self.assertIn("Hello!", first_reply.markdown[0].value)
        self.assertEqual(second.text[0].value, "What can you answer?")
        self.assertIn("misleading ads", second_reply.markdown[0].value)

    def test_supported_lookup_shows_summary_and_keeps_wording_in_sources(self):
        self.provider.return_value = {"Q1": [{"source": "S1", "text": self.quote}]}
        self.ask("Where can I search for a Commission order?")
        self.assertEqual([heading.value for heading in self.app.subheader], ["Sources"])
        self.assertEqual(self.app.chat_message[1].markdown[0].value, self.summary)
        self.assertEqual(self.app.chat_message[1].expander[0].text[0].value, self.quote)
        self.assertTrue(any("Read the official wording" in link.value for link in self.app.markdown))

    def test_rights_lookup_lists_six_rights_before_one_citation(self):
        rights = next(record for record in self.records if record["id"] == "consumer-rights")
        self.search.return_value = [(rights, None)]
        self.provider.return_value = {
            "Q1": [{"source": "S1", "text": p["text"]} for p in rights["passages"]]
        }
        self.ask("What consumer rights are listed in Section 2(9)?")
        body = [element.value for element in self.app.chat_message[1].markdown]
        self.assertEqual(body[0], "You have six main rights as a consumer:")
        self.assertEqual(len(body[1].splitlines()), 6)
        links = [value for value in body if "Read the official wording" in value]
        self.assertEqual(len(links), 1)
        self.assertIn("PDF pages 3, 4", links[0])

    def test_seller_warranty_summary_states_why_it_matters(self):
        seller = next(record for record in self.records if record["id"] == "product-seller-liability")
        self.search.return_value = [(seller, None)]
        self.provider.return_value = {"Q1": [{"source": "S1", "text": seller["passages"][0]["text"]}]}
        self.ask("Can the seller's own warranty matter under Section 86?")
        body = self.app.chat_message[1].markdown[0].value
        self.assertIn("express warranty independent of the manufacturer's", body)
        self.assertIn("failure to meet that warranty caused harm", body)

    def test_complaint_response_does_not_confuse_sending_and_reply_deadlines(self):
        procedure = next(record for record in self.records if record["id"] == "complaint-procedure")
        self.search.return_value = [(procedure, None)]
        self.provider.return_value = {"Q1": [{"source": "S1", "text": procedure["passages"][0]["text"]}]}
        self.ask("How long does the opposite party have to respond under Section 38?")
        body = self.app.chat_message[1].markdown[0].value
        self.assertIn("sends it to the other party within 21 days", body)
        self.assertIn("30 days to respond, with up to 15 extra days", body)

    def test_question_and_answer_survive_reruns_without_another_provider_call(self):
        self.provider.return_value = {"Q1": [{"source": "S1", "text": self.quote}]}
        question = "Where can I search for a Commission order?"
        self.ask(question)
        self.app.run()
        self.assertFalse(self.app.exception)
        self.assertEqual(self.app.chat_message[0].text[0].value, question)
        self.assertEqual(self.app.chat_message[1].markdown[0].value, self.summary)
        self.provider.assert_called_once()
        self.ask("How do I contact RBI?")
        self.assertEqual(self.app.chat_message[0].text[0].value, question)
        self.assertEqual(self.app.chat_message[-2].text[0].value, "How do I contact RBI?")
        self.assertFalse(self.app.chat_message[-1].subheader)

    def test_first_question_displays_only_selected_explanation_units(self):
        record = next(r for r in self.records if r["id"] == "marketplace-seller-returns")
        self.search.return_value = [(record, 0.7)]
        self.provider.return_value = {"Q1": {
            "quotes": [{"source": "S1", "text": record["passages"][0]["text"]}],
            "explanations": [{"source": "S1", "id": "E1"}],
        }}
        self.ask("The seller sent goods that do not match my order. What is the return rule?")
        body = self.app.chat_message[-1].markdown[0].value
        self.assertIn("advertised or agreed to", body)
        self.assertNotIn("services", body)
        self.assertNotIn("force majeure", body)

    def test_mixed_requests_show_supported_answer_and_name_the_unresolved_part(self):
        for suffix, limit in (
            ("can you tell me the result of my own pending case?", "outcome of a specific case"),
            ("how do I contact RBI?", "outside the scope"),
        ):
            with self.subTest(suffix=suffix):
                self.provider.reset_mock()
                self.provider.return_value = {"Q1": [{"source": "S1", "text": self.quote}]}
                self.ask(f"Where can I search for a Commission order, and {suffix}")
                reply = self.app.chat_message[-1]
                self.assertEqual(reply.warning[0].value, "I could verify only part of this request.")
                self.assertEqual([h.value for h in reply.subheader], ["Sources"])
                self.assertEqual(reply.markdown[0].value, self.summary)
                self.assertIn(suffix.rstrip("?"), [text.value for text in reply.text])
                self.assertTrue(any(limit in caption.value for caption in reply.caption))
                self.provider.assert_called_once()
                self.assertEqual(list(self.provider.call_args.args[0]), ["Q1"])
        self.assertEqual(self.search.call_count, 2)

    def test_mixed_request_provider_failure_shows_candidate_sources_not_an_answer(self):
        self.provider.side_effect = TimeoutError
        self.ask("Where can I search for a Commission order, and how do I contact RBI?")
        self.assertEqual([h.value for h in self.app.subheader], ["Candidate sources"])
        self.assertTrue(any("outside the scope" in c.value for c in self.app.chat_message[1].caption))
        self.assertFalse(any("Groq" in c.value for c in self.app.chat_message[1].caption))
        self.assertFalse(self.app.chat_message[1].warning)
        self.assertIn("I couldn't verify an answer right now", self.app.chat_message[1].info[0].value)

    def test_unvalidated_mixed_request_does_not_claim_partial_verification(self):
        self.provider.return_value = {}
        self.ask("Where can I search for a Commission order, and how do I contact RBI?")
        reply = self.app.chat_message[-1]
        self.assertFalse(reply.warning)
        self.assertIn("I couldn't verify an answer right now", reply.info[0].value)
        self.assertEqual([h.value for h in reply.subheader], ["Candidate sources"])

    def test_unsupported_request_has_no_sources_or_provider_call(self):
        self.ask("How do I contact RBI?")
        self.assertEqual(self.app.warning[0].value, "This question is outside the scope of this consumer law guide.")
        self.assertFalse(self.app.chat_message[1].caption)
        self.assertFalse(self.app.subheader)
        self.provider.assert_not_called()

    def test_weak_match_shows_one_public_sentence(self):
        self.search.return_value = []
        self.ask("Can I renew a passport?")
        reply = self.app.chat_message[1]
        self.assertEqual([warning.value for warning in reply.warning],
                         ["I couldn't verify an answer from the sources available to this guide."])
        self.assertFalse(reply.caption)
        self.assertFalse(reply.subheader)
        self.provider.assert_not_called()

    def test_timeout_and_invalid_quote_render_fallback(self):
        self.provider.side_effect = TimeoutError
        self.ask("Where can I search for a Commission order?")
        self.assertIn("I couldn't verify an answer right now", self.app.info[0].value)
        self.provider.side_effect = None
        self.provider.return_value = {"Q1": [{"source": "S1", "text": "Invented excerpt."}]}
        self.ask("Where can I search for a Commission order?")
        self.assertIn("I couldn't verify an answer right now", self.app.info[0].value)
        self.assertFalse(any("Invented excerpt" in text.value for text in self.app.text))

    def test_built_in_replies_do_not_search_or_show_a_spinner(self):
        examples = (
            ("Hello!", "Hello!"),
            ("Hi, what can you answer?", "misleading ads"),
            ("How can we use you?", "Describe what happened"),
            ("What data are you trained on?", "reference documents, not the training data"),
        )
        with patch("streamlit.spinner", wraps=st.spinner) as spinner:
            for question, expected in examples:
                self.ask(question)
                self.assertIn(expected, self.app.chat_message[-1].markdown[0].value)
            spinner.assert_not_called()
        self.search.assert_not_called()
        self.provider.assert_not_called()

    def test_legal_question_with_greeting_uses_only_the_source_spinner(self):
        self.provider.return_value = {"Q1": [{"source": "S1", "text": self.quote}]}
        with patch("streamlit.spinner", wraps=st.spinner) as spinner:
            self.ask("Hello, where can I search for a Commission order?")
            spinner.assert_called_once_with("Searching the sources...")
        self.provider.assert_called_once()
        self.assertEqual([heading.value for heading in self.app.subheader], ["Sources"])

    def test_follow_up_uses_last_grounded_topic_without_sending_previous_question(self):
        original = "Where can I search for a Commission order about the fictional Orchid dispute?"
        self.provider.return_value = {"Q1": [{"source": "S1", "text": self.quote}]}
        self.ask(original)
        self.ask("What can you answer?")
        self.ask("Where can I file it?")
        self.assertEqual(len(self.app.chat_message), 6)
        self.assertEqual(self.search.call_args.kwargs["context"], original)
        parts = self.provider.call_args.args[0]
        self.assertEqual(parts["Q1"]["question"], "Where can I file it")
        self.assertNotIn("Orchid", repr(self.provider.call_args))
        self.assertTrue(parts["Q1"]["context_topics"])
        self.assertEqual(self.app.chat_message[-1].subheader[0].value, "Sources")

    def test_late_delivery_follow_up_focuses_on_the_exception_and_keeps_the_source(self):
        returns = next(record for record in self.records if record["id"] == "marketplace-seller-returns")
        self.search.return_value = [(returns, 0.5)]
        self.provider.return_value = {"Q1": [{"source": "S1", "text": returns["passages"][0]["text"]}]}
        original = "An online marketplace seller delivered a damaged mixer and refused a refund. What do the rules say?"
        self.ask(original)
        self.ask("What if the delivery was late instead?")
        self.assertEqual(self.app.chat_message[1].markdown[0].value, returns["summary"])
        reply = self.app.chat_message[-1]
        self.assertIn("after the stated delivery date", reply.markdown[0].value)
        self.assertIn("force majeure caused the delay", reply.markdown[0].value)
        self.assertIn("Rule 6(3)", reply.caption[0].value)
        self.ask("What if it arrived late instead?")
        self.assertEqual(self.search.call_args.kwargs["context"], f"What if the delivery was late instead?\n{original}")
        self.assertNotIn("damaged mixer", repr(self.provider.call_args))

    def test_standalone_question_does_not_inherit_the_previous_topic(self):
        self.provider.return_value = {"Q1": [{"source": "S1", "text": self.quote}]}
        self.ask("Where can I search for a Commission order?")
        self.ask("Can the District Commission order a refund if it finds a product defect?")
        self.assertNotIn("context", self.search.call_args.kwargs)
        self.assertNotIn("context_topics", self.provider.call_args.args[0]["Q1"])

    def test_new_chat_clears_history_and_follow_up_context(self):
        self.provider.return_value = {"Q1": [{"source": "S1", "text": self.quote}]}
        self.ask("Where can I search for a Commission order?")
        self.app.button[0].click().run()
        self.assertFalse(self.app.chat_message)
        self.ask("What if they refuse?")
        self.assertEqual(self.app.chat_message[-1].markdown[0].value, CLARIFY)
        self.search.assert_called_once()
        self.provider.assert_called_once()

    def test_recent_unverified_question_does_not_reuse_an_older_topic(self):
        self.provider.return_value = {"Q1": [{"source": "S1", "text": self.quote}]}
        self.ask("Where can I search for a Commission order?")
        self.ask("How do I contact RBI?")
        self.ask("What if they refuse?")
        self.assertEqual(self.app.chat_message[-1].markdown[0].value, CLARIFY)
        self.search.assert_called_once()
        self.provider.assert_called_once()

    def test_history_keeps_only_the_recent_turns(self):
        self.ask("What can you answer?")
        for _ in range(MAX_TURNS):
            self.ask("Hello")
        self.assertEqual(len(self.app.chat_message), 2 * MAX_TURNS)
        self.assertEqual(self.app.chat_message[0].text[0].value, "Hello")
