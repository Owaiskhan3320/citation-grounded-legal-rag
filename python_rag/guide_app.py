"""Streamlit entrypoint for the consumer-law guide."""

from functools import partial
import json
import logging
from pathlib import Path
import sys

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

repo_root = str(Path(__file__).resolve().parents[1])
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

from python_rag.answer import CASE_OUTCOME, OUTSIDE, answer, groq_select, redact
from python_rag.conversation import CLARIFY, MAX_TURNS, VAGUE, context_after_answer, needs_context, quick_reply
from python_rag.follow_up import focused_summary
from python_rag.observability import record, record_result, request_trace, span
from python_rag.retrieval import CORPUS, REFERENCE, active, build_index, corpus_snapshot, current_date, load_model

LOGGER = logging.getLogger(__name__)
INTRO = (
    "Ask about consumer issues such as delayed refunds, misleading offers, hidden charges, or filing a complaint. "
    "Answers are based on Indian consumer protection law and e-commerce rules, with links to the relevant official sources."
)
UNVERIFIED = "I couldn't verify an answer from the sources available to this guide."
LIMIT_MESSAGES = {
    "A specific case outcome cannot be verified from the indexed sources.":
        "This guide cannot predict the outcome of a specific case.",
    "A requested topic is outside the indexed consumer-law sources.":
        "This question is outside the scope of this consumer law guide.",
    "Please ask fewer questions at a time.": "Please ask up to four questions at a time.",
}

CHAT_STYLE = """
<style>
[data-testid="stChatMessage"] {
    border: 1px solid color-mix(in srgb, #358069 19%, transparent);
    background: color-mix(in srgb, #358069 7%, transparent);
    border-radius: 0.8rem;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    border-color: color-mix(in srgb, #3977b5 24%, transparent);
    background: color-mix(in srgb, #3977b5 13%, transparent);
}
[data-testid="stChatMessageAvatarUser"], [data-testid="stChatMessageAvatarAssistant"] {
    display: none;
}
.st-key-coverage-footer button[data-testid="stPopoverButton"] p {
    font-size: 0.75rem;
}
</style>
"""

SOURCE_DESCRIPTIONS = {
    "consumer-protection-act-2019": "Explains consumer rights, complaints, and the remedies a commission can order.",
    "ecommerce-rules-2020": "Covers duties of online shops and marketplaces, including refunds and complaint handling.",
    "ecommerce-amendment-2026": "Updates selected obligations for online shopping platforms.",
    "advertising-guidelines-2022": "Explains rules for misleading ads and endorsements.",
    "dark-patterns-guidelines-2023": "Explains shopping tricks such as hidden charges and subscriptions that are difficult to cancel.",
    "commission-jurisdiction-rules-2021": "Explains which level of consumer commission hears an ordinary complaint based on the amount paid.",
    "nch-official-guidance": "Shows how to contact the National Consumer Helpline.",
    "nch-official-faq": "Answers common questions about using the Consumer Helpline.",
    "ejagriti-nic-overview": "Describes the online portal for consumer complaints and case searches.",
    "ejagriti-official-help-links": "Links to official help for using the consumer complaint portal.",
}

CONSUMER_RIGHTS = (
    "**Safety:** Be protected from the marketing of goods or services that can harm people or property.",
    "**Information:** Know what you're paying for, including its quality, quantity, strength, purity, standards and price.",
    "**Choice:** Have access to a variety of goods or services at competitive prices, wherever possible.",
    "**Being heard:** Have the appropriate body listen to and consider your concerns.",
    "**A remedy:** Seek help to put things right if you face unfair or restrictive business practices or exploitation.",
    "**Awareness:** Learn about your rights as a consumer.",
)


@st.cache_data(show_spinner=False)
def source_metadata(as_of):
    records, _ = corpus_snapshot()
    records = [record for record in records if active(record, as_of)]
    manifest = json.loads(CORPUS.with_name("sources.json").read_text(encoding="utf-8"))
    return records, {source["id"]: source for source in manifest["sources"]}


@st.cache_resource(show_spinner=False)
def load_pipeline():
    model = load_model()
    index, records = build_index(model)
    return model, index, records


def show_source(source, manifest):
    by_document = {}
    for passage in source["passages"]:
        pages = by_document.setdefault(passage["source_id"], set())
        if passage.get("page"):
            pages.add(passage["page"])
    for source_id, pages in by_document.items():
        metadata = manifest[source_id]
        st.caption(f"{metadata['title']} · {source['section']}")
        page_label = ""
        if pages:
            unit = "page" if len(pages) == 1 else "pages"
            page_label = f" (PDF {unit} {', '.join(map(str, sorted(pages)))})"
        st.markdown(f"[Read the official wording]({metadata['official_url']}){page_label}")
    with st.expander(f"Source excerpts: {source['title']}"):
        for passage in source["passages"]:
            if passage.get("page"):
                st.caption(f"PDF page {passage['page']}")
            st.text(passage["text"])


def show_summaries(labels, sources, records, quotes, question=None):
    for label in labels:
        source = sources[label]
        record = records[source["record_id"]]
        if len(labels) > 1:
            st.markdown(f"**{source['title']}**")
        if record["id"] == "consumer-rights":
            st.write("You have six main rights as a consumer:")
            st.markdown("\n".join(f"- {right}" for right in CONSUMER_RIGHTS))
        else:
            summary = focused_summary(question, record["id"],
                                      [q["text"] for q in quotes if q["source"] == label]) if question else None
            st.write(summary or record["summary"])


def show_result(result, manifest, records, *, follow_up=False):
    mode = result["mode"]
    sources = result["sources"]
    parts = result["parts"]
    if mode == "not_verified":
        reason = next(iter(parts.values()))["limit"] if len(parts) == 1 else None
        st.warning(LIMIT_MESSAGES.get(reason, UNVERIFIED))
        return
    elif mode == "partial":
        if result["quotes"]:
            st.warning("I could verify only part of this request.")
        else:
            st.info("I couldn't verify an answer right now. You can review the candidate sources below.")
    elif mode == "excerpts":
        st.info("I couldn't verify an answer right now. You can review the candidate sources below.")

    selected, candidates = {}, {}
    for part in parts.values():
        if len(parts) > 1:
            st.text(part["question"])
        if part["quotes"]:
            labels = dict.fromkeys(quote["source"] for quote in part["quotes"])
            if part.get("explanations") and not any(sources[label]["record_id"] == "consumer-rights" for label in labels):
                for explanation in part["explanations"]:
                    st.write(explanation["text"])
            else:
                show_summaries(labels, sources, records, part["quotes"], part["question"])
            selected.update(labels)
        else:
            if part["limit"]:
                st.caption(LIMIT_MESSAGES.get(part["limit"], UNVERIFIED))
            elif len(parts) > 1:
                st.caption("Only candidate excerpts are available for this part.")
            candidates.update(dict.fromkeys(part["source_ids"]))
    if selected:
        st.subheader("Sources")
        for label in selected:
            show_source(sources[label], manifest)
    remaining = [label for label in candidates if label not in selected]
    if remaining:
        st.subheader("Candidate sources")
        for label in remaining:
            show_source(sources[label], manifest)


def show_reply(turn):
    with st.chat_message("assistant"):
        if "reply" in turn:
            st.write(turn["reply"])
        else:
            records, manifest = source_metadata(turn["as_of"])
            show_result(turn["result"], manifest, {record["id"]: record for record in records},
                        follow_up=turn.get("follow_up", False))


def show_question(question):
    with st.chat_message("user"):
        st.text(question)


def respond(question, turns, as_of):
    display_question = redact(question)
    reply = quick_reply(question)
    if reply:
        return {"question": display_question, "reply": reply}

    context = None
    if not any(pattern.search(question) for pattern in (REFERENCE, OUTSIDE, CASE_OUTCOME)):
        if VAGUE.fullmatch(question.rstrip("?!. ")):
            return {"question": display_question, "reply": CLARIFY}
        if needs_context(question):
            last_legal_turn = next((turn for turn in reversed(turns) if "result" in turn), {})
            context = last_legal_turn.get("context")
            if context is None:
                return {"question": display_question, "reply": CLARIFY}

    with st.spinner("Searching the sources..."):
        try:
            key = st.secrets.get("GROQ_API_KEY", "")
        except StreamlitSecretNotFoundError:
            key = ""
        selector = partial(groq_select, api_key=key) if key else None
        try:
            trace_settings = {name: st.secrets.get(name, "") for name in (
                "CONSUMER_LAW_TRACE_ENABLED", "LANGSMITH_API_KEY", "CONSUMER_LAW_ENVIRONMENT")}
        except StreamlitSecretNotFoundError:
            trace_settings = None
        with request_trace(trace_settings, question_chars=len(question)):
            record(source_as_of=as_of)
            with span("pipeline-load"):
                pipeline = load_pipeline()
            result = answer(question, *pipeline, as_of, select=selector, context=context)
            record_result(result)
    if result.get("diagnostic"):
        LOGGER.warning("Source selection unavailable: %s", result["diagnostic"])
    return {"question": display_question, "result": result, "as_of": as_of,
            "follow_up": context is not None,
            "context": context_after_answer(display_question, result, context)}


def new_chat():
    st.session_state.pop("guide_turns", None)


def show_chat_footer(records, manifest, as_of):
    # The pinned Streamlit 1.55 exposes the chat footer as _bottom.
    footer = getattr(st, "bottom", None) or st._bottom
    with footer.container(horizontal=True, horizontal_alignment="distribute", key="chat-footer"):
        st.button("New chat", on_click=new_chat)
        with st.container(width="content", gap=None, key="coverage-footer"):
            with st.popover("Sources and coverage", type="tertiary"):
                by_source = {}
                for record in records:
                    by_source.setdefault(record["source_id"], set()).add(record["effective_from"])
                for source_id, dates in by_source.items():
                    source = manifest[source_id]
                    st.markdown(f"**[{source['title']}]({source['official_url']})**")
                    st.write(SOURCE_DESCRIPTIONS.get(source_id, "Official source for indexed provisions."))
                    st.caption(f"Indexed record effective dates: {', '.join(sorted(dates))}")
                checked = max((record["checked_on"] for record in records), default="not available")
                st.caption(f"{len(records)} active records as of {as_of}. Latest source check: {checked}.")
                st.markdown("**Not covered:** Individual case outcomes, banking disputes, food-label rules, "
                            "privacy, tenancy, or criminal procedure.")
            st.caption("Not legal advice.", text_alignment="right")


st.set_page_config(page_title="Consumer Law Guide")
st.html(CHAT_STYLE)
st.title("Consumer Law Guide")
st.write(INTRO)
as_of = current_date()
active_records, manifest = source_metadata(as_of)
turns = st.session_state.setdefault("guide_turns", [])

# A top-level chat input is pinned below the scrolling message history.
question = st.chat_input("Ask a question about consumer rights", max_chars=600)
show_chat_footer(active_records, manifest, as_of)
submitted = (question or "").strip()
visible_turns = turns[-(MAX_TURNS - 1):] if submitted else turns
for turn in visible_turns:
    show_question(turn["question"])
    show_reply(turn)

if submitted:
    show_question(redact(submitted))
    turn = respond(submitted, turns, as_of)
    turns.append(turn)
    del turns[:-MAX_TURNS]
    show_reply(turn)
