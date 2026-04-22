import json
from datetime import datetime
from enum import StrEnum

from dydantic import create_model_from_schema
from pydantic import BaseModel, model_validator
from sqlalchemy import JSON, BigInteger, String
from sqlmodel import Field, Relationship, SQLModel

# import logging
# logging.basicConfig()
# logging.getLogger('sqlalchemy.engine').setLevel(logging.INFO)


# Save model schema to Dict and optionally do JSON
def save_model_schema(model_class: type[BaseModel], filepath: str | None = None) -> dict[str, any]:
    schema = model_class.model_json_schema()
    if filepath:
        with open(filepath, "w") as f:
            json.dump(schema, f, indent=2)

    return schema


# Load and create model from schema
def load_model_from_schema(
    schema: dict[str, any] | None = None,
    filepath: str | None = None,
    ignore_required: bool = True,
) -> type[BaseModel]:
    if schema is None and filepath is None:
        raise ValueError("Must either give schema or filepath")

    if filepath is not None:
        with open(filepath) as f:
            schema = json.load(f)

    if ignore_required:
        # Make all properties optional by removing required field
        if "required" in schema:
            del schema["required"]

        # Make nested properties optional too
        if "properties" in schema:
            for prop in schema["properties"].values():
                if isinstance(prop, dict):
                    if "required" in prop:
                        del prop["required"]
                    if "properties" in prop:
                        for nested_prop in prop["properties"].values():
                            if isinstance(nested_prop, dict) and "required" in nested_prop:
                                del nested_prop["required"]

    # Create a new model class dynamically
    return create_model_from_schema(schema)


class GenerationFilters(BaseModel):
    provider: str | None = None
    model: str | None = None
    template_id: int | None = None
    prompting_strategy_id: int | None = None
    report_id: int | None = None
    created_after: datetime | None = None
    created_before: datetime | None = None
    only_incomplete: bool = False
    sort_by: str | None = None  # Field to sort by
    sort_order: str | None = "desc"  # "asc", "desc", or "natural"


class GenerateModel(BaseModel):
    input_text: str | None = None
    template: str | None = None
    template_id: int | None = None
    report_id: int | None = None
    prompting_id: int
    provider: str = "ollama"
    model: str = "llama3.2:3b"
    options: dict | None = None

    @model_validator(mode="after")
    def validate_template_or_template_id(self) -> "GenerateModel":
        template = self.template
        template_id = self.template_id

        if template is None and template_id is None:
            raise ValueError("At least one of template or template_id must be provided")

        return self

    @model_validator(mode="after")
    def validate_report_or_input_text(self) -> "GenerateModel":
        input_text = self.input_text
        report_id = self.report_id

        if report_id is None and input_text is None:
            raise ValueError("At least one of report_id or input_text must be provided")

        return self


class GenerateCollectionModel(BaseModel):
    collection_id: int
    template_id: int
    prompting_id: int
    provider: str = "ollama_server"
    model: str = "llama3.2:3b"
    skip_existing: bool = True
    options: dict | None = None


class Generation(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    total_duration: int = Field(sa_type=BigInteger)
    load_duration: int = Field(sa_type=BigInteger)
    prompt_eval_count: int = Field(sa_type=BigInteger)
    prompt_eval_duration: int = Field(sa_type=BigInteger)
    eval_count: int = Field(sa_type=BigInteger)
    eval_duration: int = Field(sa_type=BigInteger)
    template: str = Field(sa_type=String())
    input_text: str = Field(sa_type=String())
    prompt: str = Field(sa_type=String())
    response: str = Field(sa_type=String())
    validation_success: bool
    provider: str = Field(sa_type=String(), index=True)
    model: str = Field(sa_type=String(), index=True)
    template_id: int | None = Field(default=None, foreign_key="template.id", index=True)
    report_id: int | None = Field(default=None, foreign_key="reporttext.id", index=True)
    prompting_strategy_id: int | None = Field(
        default=None, foreign_key="promptingstrategy.id", index=True
    )
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    options: str | None = Field(sa_type=String(), default=None)

    # Add relationship (no eager loading by default)
    ratings: list["Rating"] = Relationship(back_populates="generation")


class GenerationResponse(BaseModel):
    result_parsed: dict  # Now contains {"key": {"value": ..., "source": ...}}
    result_parsed_raw: dict  # The original flat key-value pairs
    generation: Generation


class Template(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(sa_type=String(), unique=True, index=True)
    schema_model_json: dict = Field(sa_type=JSON)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Rating(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    generation_id: int = Field(foreign_key="generation.id", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Add relationships
    generation: Generation = Relationship(back_populates="ratings")
    items: list["RatingItem"] = Relationship(back_populates="rating")


class RatingItemCreate(BaseModel):
    key: str
    user: str | None
    value: str | bool | None = None
    accepted: bool = True
    deny_reason: str | None = None
    comments: str | None = None
    correct_answer: str | None = None
    created_from: str = "manual"
    has_source: bool | None = False
    correct_source: str | None = None
    source: str | None = None


class RatingItem(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    rating_id: int = Field(foreign_key="rating.id", index=True)
    key: str = Field(sa_type=String(), index=True)
    value: str | None = Field(default=None, sa_type=String())
    revision: int = Field(default=None, index=True)  # Will be set automatically
    accepted: bool = Field(default=True)
    deny_reason: str | None = Field(default=None, sa_type=String())
    comments: str | None = Field(default=None, sa_type=String())
    correct_answer: str | None = Field(default=None, sa_type=String())
    created_at: datetime = Field(default_factory=datetime.utcnow)
    created_from: str = Field(default="manual", sa_type=String())
    user: str | None = Field(default=None, sa_type=String())
    has_source: bool | None = Field(default=None)
    correct_source: str | None = Field(default=None, sa_type=String())
    source: str | None = Field(default=None, sa_type=String())

    rating: Rating = Relationship(back_populates="items")

    class Config:
        table_name = "ratingitem"
        sa_unique_constraints = [("rating_id", "key", "revision")]

    @staticmethod
    def get_next_revision(session, rating_id: int, key: str) -> int:
        from sqlalchemy import func, select

        # Get the maximum revision for this rating_id and key combination
        statement = select(func.coalesce(func.max(RatingItem.revision), 0)).where(
            RatingItem.rating_id == rating_id, RatingItem.key == key
        )
        result = session.exec(statement).first()
        return result[0] + 1


class ReportTextCollectionLink(SQLModel, table=True):
    collection_id: int = Field(foreign_key="reporttextcollection.id", primary_key=True, index=True)
    report_id: int = Field(foreign_key="reporttext.id", primary_key=True, index=True)


class ReportTextCollection(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(sa_type=String(), unique=True, index=True)
    is_public: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    reports: list["ReportText"] = Relationship(
        back_populates="collections", link_model=ReportTextCollectionLink
    )


class ReportText(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    text: str = Field(sa_type=String())
    hash: str | None = Field(default=None, sa_type=String(), unique=True, index=True)
    patient_id: str | None = Field(default=None, sa_type=String())
    date: datetime = Field(default_factory=datetime.utcnow)
    modality: str | None = Field(default=None, sa_type=String())
    report_number_day: int = Field(default=1)

    collections: list[ReportTextCollection] = Relationship(
        back_populates="reports", link_model=ReportTextCollectionLink
    )


class PromptingStrategy(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    filename: str = Field(sa_type=String(), unique=True, index=True)
    author: str | None = Field(default=None, sa_type=String())


class ReportTextRead(BaseModel):
    id: int
    text: str
    hash: str
    patient_id: str | None
    date: datetime
    modality: str | None
    report_number_day: int
    collections: list[ReportTextCollection]

    class Config:
        from_attributes = True


class PaginatedReportResponse(BaseModel):
    total: int
    count: int
    offset: int
    items: list[ReportTextRead]

    class Config:
        from_attributes = True


class ReportTextCollectionRead(BaseModel):
    id: int
    name: str
    is_public: bool
    created_at: datetime
    updated_at: datetime
    reports: list[ReportTextRead]

    class Config:
        from_attributes = True


class RatingWithItemCount(BaseModel):
    id: int
    generation_id: int
    created_at: datetime
    item_count: int
    complete: bool

    class Config:
        from_attributes = True


class RatingsResponse(BaseModel):
    ratings: list[RatingWithItemCount]

    class Config:
        from_attributes = True


class GenerationMetadata(BaseModel):
    id: int
    provider: str
    model: str
    report_id: int | None
    template_id: int | None
    prompting_strategy_id: int | None
    created_at: str
    has_complete_ratings: bool = False

    class Config:
        from_attributes = True


class GenerationsMetadataResponse(BaseModel):
    total: int
    count: int
    offset: int
    generations: list[GenerationMetadata]

    class Config:
        from_attributes = True


class GenerationByReportItem(BaseModel):
    generation_id: int
    report_id: int
    provider: str
    model: str
    template_id: int
    prompting_strategy_id: int
    created_at: str
    validation_success: bool
    total_duration: int
    eval_duration: int
    total_ratings: int
    complete_ratings: int
    has_complete_rating: bool

    class Config:
        from_attributes = True


class GenerationsByReportCriteria(BaseModel):
    model: str
    template_id: int
    prompting_strategy_id: int
    provider: str | None = None
    collection_id: int | None = None

    class Config:
        from_attributes = True


class GenerationsByReportResponse(BaseModel):
    criteria: GenerationsByReportCriteria
    total_reports: int
    generations_by_report: dict[str, GenerationByReportItem]

    class Config:
        from_attributes = True


class TokenCountResponse(BaseModel):
    input_text: str
    model: str
    token_count: int


class BackgroundGenerationResponse(BaseModel):
    message: str
    task_id: str


class TaskStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class BackgroundTask(SQLModel, table=True):
    id: str = Field(primary_key=True)  # UUID string
    task_type: str = Field(sa_type=String())
    status: TaskStatus = Field(default=TaskStatus.PENDING)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_message: str | None = Field(default=None, sa_type=String())
    progress: int = Field(default=0)  # 0-100
    total_items: int | None = None
    processed_items: int = Field(default=0)
    task_metadata: dict | None = Field(default=None, sa_type=JSON)  # Store task-specific data


class TaskStatusResponse(BaseModel):
    id: str
    task_type: str
    status: TaskStatus
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    error_message: str | None
    progress: int
    total_items: int | None
    processed_items: int
    task_metadata: dict | None


class AnalysisMatrixItem(BaseModel):
    generation_id: int | None = None
    has_complete_rating: bool = False
    created_at: str | None = None

    class Config:
        from_attributes = True


class AnalysisMatrixResponse(BaseModel):
    template: int | None = None
    provider: str | None = None
    collection_id: int | None = None
    comparison_type: str  # "model" or "strategy"
    columns: list[str]  # Model names or strategy IDs as strings
    rows: list[int]  # Report IDs
    matrix: dict[str, dict[str, AnalysisMatrixItem]]  # matrix[report_id][column] = item

    class Config:
        from_attributes = True


class CorrectAnswerSource(BaseModel):
    rating_id: int
    generation_id: int
    value: str
    source_type: str  # "accepted_value" or "correct_answer"
    rating_item_id: int
    created_at: datetime
    comments: str | None = None

    class Config:
        from_attributes = True


class CorrectAnswersResponse(BaseModel):
    report_id: int
    template_id: int
    key: str
    correct_answers: list[CorrectAnswerSource]
    total_count: int

    class Config:
        from_attributes = True
