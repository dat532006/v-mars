"""Pydantic models for the Round Workspace API (``/api/aic/workspace*``).

Separate from ``aic_models.py`` for the same reason that file is separate from
``models.py``: these describe *review state that persists*, not a single
stateless retrieval call. Mixing them would put a 100-slot ranking payload in
the same module as the request that produces one, and the two have different
lifetimes and different validation rules.

Nothing here re-declares a retrieval field. A workspace search request carries
no arms, no ``k`` and no ``top``: the round's retrieval profile is server-side
authority (U4), and letting the browser name those again is exactly the
"operator silently changed the baseline" hole the profile exists to close.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from backend.aic.submission import MAX_ANSWER_CHARS

QueryType = Literal["kis", "qa", "trake"]
SubmissionFramePolicy = Literal[
    "SAFE_MAPPED_ONLY",
    "VALIDATED_INTERMEDIATE_KIS_QA",
]
SubmissionMode = Literal[
    "SELECTED_ONLY",
    "TOP_N",
    "HUMAN_FIRST_WITH_OPTIONAL_MACHINE_TAIL",
]

MAX_NAME_CHARS = 120
MAX_TEXT_CHARS = 8000
MAX_SLOTS = 100
MAX_EVENTS = 12
#: One drop of BTC query files. The real round is 24; this is generous headroom
#: without letting a stray folder selection post ten thousand files.
MAX_IMPORT_FILES = 300


class WorkspaceCreateRequest(BaseModel):
    name: str = Field("", max_length=MAX_NAME_CHARS)
    operator: str = Field("", max_length=MAX_NAME_CHARS)


class ManifestBindingRequest(BaseModel):
    round_id: str = Field(..., min_length=1, max_length=120)
    manifest_path: str = Field(..., min_length=1, max_length=1000)
    manifest_sha256: str = Field(..., pattern=r"^[a-fA-F0-9]{64}$")
    expected_query_count: int = Field(..., ge=1, le=300)
    confirmed: Literal[True]
    revision: int


class QueryReviewNotesRequest(BaseModel):
    source_note: str = Field("", max_length=4000)
    ambiguity_flag: bool = False
    interpretation_note: str = Field("", max_length=4000)
    revision: int


class FramePolicyRequest(BaseModel):
    """Explicit persisted opt-in; omission/new workspaces always stay safe."""

    policy: SubmissionFramePolicy
    reason: str = Field("", max_length=500)
    revision: int | None = None


class SubmissionPolicyModel(BaseModel):
    mode: SubmissionMode
    depth: int = Field(100, ge=1, le=100)
    fill_with_machine_fallback: bool = False


class GlobalSubmissionPolicyRequest(BaseModel):
    policy: SubmissionPolicyModel
    reason: str = Field("", max_length=500)
    revision: int | None = None


class QuerySubmissionPolicyRequest(BaseModel):
    #: ``None`` removes the override and returns to the global policy.
    policy: SubmissionPolicyModel | None = None
    reason: str = Field("", max_length=500)
    revision: int | None = None


class SubmissionSelectionRequest(BaseModel):
    action: Literal[
        "add", "remove", "move_up", "move_down", "move_first", "reorder", "restore_machine"
    ]
    original_rank: int | None = Field(None, ge=1, le=100)
    ordered_original_ranks: list[int] = Field(default_factory=list, max_length=100)
    reason: str = Field("", max_length=500)
    revision: int | None = None

    @field_validator("ordered_original_ranks")
    @classmethod
    def _selection_ranks_are_bounded(cls, value: list[int]) -> list[int]:
        if any(rank < 1 or rank > 100 for rank in value):
            raise ValueError("selection machine ranks must be 1..100")
        return value


class QueryCreateRequest(BaseModel):
    """Copy/Paste intake — the path that needs no file at all."""

    query_id: str = Field(..., min_length=1, max_length=80)
    query_type: QueryType
    #: Verbatim BTC text. Immutable once the query is saved; the operator edits
    #: ``search_text_*`` instead, and only until Machine LOCK.
    btc_source_text: str = Field("", max_length=MAX_TEXT_CHARS)
    search_text_vi: str = Field("", max_length=MAX_TEXT_CHARS)
    search_text_en: str = Field("", max_length=MAX_TEXT_CHARS)
    events: list[str] = Field(default_factory=list, max_length=MAX_EVENTS)
    events_en: list[str] = Field(default_factory=list, max_length=MAX_EVENTS)
    #: What to do when this query id already exists. Never "silently replace".
    on_conflict: Literal["reject", "replace"] = "reject"

    @field_validator("events", "events_en")
    @classmethod
    def _events_are_bounded(cls, value: list[str]) -> list[str]:
        for text in value:
            if len(text) > MAX_TEXT_CHARS:
                raise ValueError("an event description is over the ceiling")
        return value


class QueryUpdateRequest(BaseModel):
    """Edit the search text before LOCK. ``btc_source_text`` is not here."""

    search_text_vi: str | None = Field(None, max_length=MAX_TEXT_CHARS)
    search_text_en: str | None = Field(None, max_length=MAX_TEXT_CHARS)
    events: list[str] | None = Field(None, max_length=MAX_EVENTS)
    events_en: list[str] | None = Field(None, max_length=MAX_EVENTS)


class ImportFile(BaseModel):
    """One dropped file, as text.

    Sent decoded rather than base64: the browser reads a ``.txt`` with
    ``FileReader.readAsText(file, "utf-8")``, and base64 would double the
    payload to protect bytes that are already characters. The consequence is
    that a file which is *not* valid UTF-8 fails in the browser rather than on
    the server — so the client reports that as ``ENCODING_ERROR`` itself, using
    the same code the server would have used, and the operator sees one
    vocabulary either way.
    """

    filename: str = Field(..., min_length=1, max_length=255)
    content: str = Field("", max_length=MAX_TEXT_CHARS * 4)


class ImportRequest(BaseModel):
    files: list[ImportFile] = Field(default_factory=list, max_length=MAX_IMPORT_FILES)
    #: ``false`` returns the preview only. The operator sees every verdict
    #: before anything enters the workspace.
    commit: bool = False
    #: Query ids the operator has explicitly agreed to overwrite. An id not in
    #: this list that already exists is reported as a conflict, never replaced.
    replace: list[str] = Field(default_factory=list, max_length=MAX_IMPORT_FILES)


class ImportVerdict(BaseModel):
    filename: str
    ok: bool
    code: str = ""
    message: str = ""
    query_id: str = ""
    query_type: str = ""
    n_events: int = 0
    preview: str = ""
    #: This id is already in the workspace. Carries what would happen.
    conflict: Literal["", "exists", "locked", "will_replace"] = ""


class ImportResponse(BaseModel):
    committed: bool
    verdicts: list[ImportVerdict]
    imported: list[str] = Field(default_factory=list)
    replaced: list[str] = Field(default_factory=list)
    rejected: int = 0
    conflicts: list[str] = Field(default_factory=list)


class SearchQueryRequest(BaseModel):
    """Run this workspace query through the round's retrieval profile.

    No retrieval knobs. ``advanced`` is the one escape hatch and it is loud:
    the resulting ranking is marked NON-STANDARD for the rest of its life and
    can never enter an official pack.
    """

    advanced: bool = False
    #: The same opt-in carried by ``AicSearchRequest``. False is the exact
    #: legacy workspace path; true lets the workspace consume X3 final slots
    #: when the Search V2 response contains a complete usable set.
    experimental_search_v2: bool = False
    #: The operator UI's normal path. Search still persists first, then asks
    #: the existing Machine LOCK contract to lock the stored ranking. Keeping
    #: this opt-in preserves API callers that intentionally inspect the
    #: MACHINE_RESULT state before locking.
    auto_lock: bool = False
    #: Only read when ``advanced`` is true.
    arms: list[str] = Field(default_factory=list, max_length=8)
    k: int | None = Field(None, ge=1, le=60)
    top: int | None = Field(None, ge=1, le=MAX_SLOTS)
    allow_nmt: bool = False
    trake_prior_weight: float = Field(0.0, ge=0.0, le=10.0)
    trake_fusion: Literal["additive", "rrf"] = "additive"
    max_slots_per_video: int | None = Field(None, ge=1, le=MAX_SLOTS)


class LockRequest(BaseModel):
    """Freeze the machine ranking.

    ``slots`` is what ``loadMachineSlots(results)`` produced in the browser —
    the one writer of ``machine`` — and the server checks every ``machine``
    record against the results it stored when it ran the search. A slot the
    browser invented, reordered or edited fails that check and the whole lock
    is refused, so wiring the seam does not mean trusting the client.
    """

    slots: list[dict[str, Any]] = Field(default_factory=list, max_length=MAX_SLOTS)
    #: Server-authored equivalent of ``loadMachineSlots(results)``. Used only
    #: by Search -> auto-LOCK and Retry LOCK; all validation below remains the
    #: same validation used for client-projected manual Machine LOCK.
    use_stored_results: bool = False
    #: The escape hatch for a degraded ranking. Explicit, and it stamps the
    #: query NON-STANDARD + DEGRADED for good.
    debug_lock: bool = False
    reason: str = Field("", max_length=500)


class ReviewSaveRequest(BaseModel):
    """The reviewed order after one mutation, plus what to write in the ledger."""

    slots: list[dict[str, Any]] = Field(default_factory=list, max_length=MAX_SLOTS)
    #: What the operator just did. Drives ``HUMAN_TOUCHED`` and the ledger row.
    kind: Literal[
        "approval",
        "group",
        "rank",
        "exclude",
        "trake_event",
        "suggestion",
        "manual_injection",
        "within_video_search",
        "reset",
    ] = "rank"
    rank: int | None = None
    from_value: str = Field("", max_length=200)
    to_value: str = Field("", max_length=200)
    source: str = Field("", max_length=40)
    reason: str = Field("", max_length=500)
    #: The revision the client last read. Refused if the file has moved on.
    revision: int | None = None


class ManualFrameImportRequest(BaseModel):
    """Insert one authoritative mapped frame into a locked review list."""

    video_id: str = Field(..., min_length=1, max_length=64)
    frame_idx: int = Field(..., ge=0)
    destination_rank: int = Field(..., ge=1, le=MAX_SLOTS)
    revision: int | None = None


class AnswerRequest(BaseModel):
    """Set and/or confirm a Q&A answer.

    Confirmation binds the pair ``(video_id, frame_id)`` of rank 1 plus the
    locked snapshot — never ``frame_id`` alone. Two different videos can both
    hold frame 3010, and an answer confirmed for one of them reading as valid
    for the other is the exact failure this shape prevents.
    """

    answer: str | None = Field(None, max_length=MAX_ANSWER_CHARS)
    confirm: bool = False
    revision: int | None = None
    expect_visual_sha256: str = ""
    reason: str = Field("", max_length=500)


class ConfirmReviewRequest(BaseModel):
    confirmed: bool = True
    operator: str = Field("", max_length=MAX_NAME_CHARS)
    reason: str = Field("", max_length=500)


class PackRequest(BaseModel):
    in_pack: bool = True
    reason: str = Field("", max_length=500)
    #: Put a locked query in the pack **without** a REVIEWED mark.
    #:
    #: The rehearsal half of ``FreezeRequest.allow_incomplete``. The safety
    #: submission the runbook schedules before the review round is a pack of
    #: machine answers nobody has looked at yet — and the ordinary gate below
    #: refuses exactly that, which left an operator two ways to get one: press
    #: REVIEWED on 24 queries they have not seen, or leave the UI for the CLI.
    #: The first is the overclaim every gate here exists to prevent.
    #:
    #: So the honest path is a flag that says out loud what is happening. A
    #: query packed this way is still locked, still baseline, still free of
    #: per-query blockers; the only thing missing is the human, and the freeze
    #: it lands in is stamped ``incomplete`` so the pack can never come back
    #: ``upload_ready``.
    allow_unreviewed: bool = False


class FreezeRequest(BaseModel):
    """Turn the reviewed round into an immutable server-side artifact.

    Takes no state: everything it freezes is already in the workspace. A freeze
    request that carried the rows would be freezing what the browser believes,
    which is the opposite of the point.
    """

    note: str = Field("", max_length=500)
    #: Freeze a round that does not cover the manifest.
    #:
    #: Off by default. Every packed query must still be **locked**, baseline
    #: and free of per-query blockers — a Q&A still needs its answer bound to
    #: rank 1's identity, a TRAKE row still needs ``n_events`` frames.
    #:
    #: What it waives is *coverage* and the *REVIEWED* mark, and both waivers
    #: are recorded on the freeze so the pack built from it can never come back
    #: ``upload_ready``. Review is in here because of the shape of a submission
    #: night: the runbook schedules a safety pack **before** the review round
    #: (SoiMat §3, 19g55 — "bản an toàn, chưa soi"), and while REVIEWED was
    #: mandatory the only ways to produce one were to press it on 24 queries
    #: nobody had seen, or to leave the UI. A gate that can only be satisfied
    #: by lying to it is not a gate.
    allow_incomplete: bool = False


class PackSubmissionRequest(BaseModel):
    """Build the official ZIP from a freeze that already exists.

    ``expect_reviewed_sha256`` is the CLI's ``--expect-ranked-sha256`` promise
    made in-process: the pack is built from the frozen rows, and if the
    workspace has moved since the freeze the request is refused rather than
    packing something nobody approved.
    """

    expect_reviewed_sha256: str = Field(..., min_length=64, max_length=64)
    manifest_path: str = Field("", max_length=512)
    require_complete: bool = True
    #: Never remembered between requests — the client must ask again each time.
    debug_export: bool = False
    #: Explicit UI intent. Legacy callers retain their flags, but any rehearsal
    #: request is permanently test-only and cannot be promoted by flag changes.
    package_mode: Literal["test", "final"] | None = None
    #: Optional immutable best-of-three slot.  Legacy/test callers may omit it;
    #: numbered attempts are reserved for final competition packages.
    attempt: Literal[1, 2, 3] | None = None


class BlockerModel(BaseModel):
    code: str
    message: str


class QueryView(BaseModel):
    """One query as every screen sees it. State is derived here, never counted twice."""

    query_id: str
    query_type: str
    btc_source_text: str
    btc_source_sha256: str
    search_text_vi: str
    search_text_en: str
    events: list[str]
    events_en: list[str]
    n_events: int | None
    normalized_query_sha256: str = ""
    duplicate_of: str = ""
    source_filename: str
    created_at: str
    updated_at: str
    state: str
    badges: list[str]
    blockers: list[BlockerModel]
    search_state: str
    search_error: str
    search_meta: dict[str, Any]
    locked: bool
    lock: dict[str, Any] | None
    slots: list[dict[str, Any]]
    human_touched: bool
    human_review_confirmed: bool
    #: When and by whom, so a screen can say whether the round moved since. A
    #: confirmation is about the content that was on screen at that moment, and
    #: an edit afterwards does not undo it — but it must not be invisible either.
    review_confirmed_at: str = ""
    review_confirmed_by: str = ""
    answer: str
    answer_confirmation: dict[str, Any] | None
    source_note: str = ""
    ambiguity_flag: bool = False
    interpretation_note: str = ""
    qa_visual_sha256: str = ""
    qa_status: str
    qa_message: str
    trake_problems: list[str]
    duplicate_slots: int
    in_pack: bool
    selected_for_submission: list[int] = Field(default_factory=list)
    submission_policy_override: SubmissionPolicyModel | None = None
    submission_selection_explicit: bool = True
    submission_policy_source: Literal["global", "query_override"] = "global"
    submission_preview: dict[str, Any] = Field(default_factory=dict)


class WorkspaceView(BaseModel):
    schema_version: int
    workspace_id: str
    name: str
    created_at: str
    updated_at: str
    revision: int
    operator: str
    config_snapshot: dict[str, Any]
    manifest_status: dict[str, Any] = Field(default_factory=dict)
    queries: list[QueryView]
    counts: dict[str, int]
    freeze: dict[str, Any] | None
    submission: dict[str, Any] | None
    submission_frame_policy: SubmissionFramePolicy = "SAFE_MAPPED_ONLY"
    submission_policy: SubmissionPolicyModel = Field(
        default_factory=lambda: SubmissionPolicyModel(
            mode="TOP_N", depth=100, fill_with_machine_fallback=True
        )
    )
    submission_attempts: list[dict[str, Any]] = Field(default_factory=list)
    #: What the *live* config says right now, versus the snapshot above. Drift
    #: between them is shown, not silently accepted.
    round_policy: dict[str, Any]
    policy_readable: bool


class WorkspaceSummary(BaseModel):
    workspace_id: str
    readable: bool
    name: str = ""
    created_at: str = ""
    updated_at: str = ""
    revision: int = 0
    queries: int = 0
    error: str = ""


class LedgerResponse(BaseModel):
    workspace_id: str
    entries: list[dict[str, Any]]
    total: int
