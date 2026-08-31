"""
数据库模型。基于 pycore/integrations/db/models.py 模板扩展。

表与字段名严格对齐 docs/data-model.md，禁止自造列名。
"""

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """SQLAlchemy 声明式基类。"""

    pass


class Learner(Base):
    """学习者。"""

    __tablename__ = "learners"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class LearningGoal(Base):
    """学习目标。"""

    __tablename__ = "learning_goals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    learner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learners.id"), nullable=False, index=True
    )
    intent: Mapped[str] = mapped_column(String(32), nullable=False)
    job_title: Mapped[str] = mapped_column(String(100), nullable=False)
    desired_outcome: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="draft", server_default="draft"
    )
    organize_retry_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Material(Base):
    """资料（文档或书名）。"""

    __tablename__ = "materials"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    learner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learners.id"), nullable=False, index=True
    )
    learning_goal_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learning_goals.id"), nullable=False, index=True
    )
    material_type: Mapped[str] = mapped_column(String(16), nullable=False)
    filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    storage_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    book_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="submitted", server_default="submitted"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class KnowledgeItem(Base):
    """知识条目。"""

    __tablename__ = "knowledge_items"
    __table_args__ = (
        Index("ix_knowledge_items_goal_status", "learning_goal_id", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    learner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learners.id"), nullable=False, index=True
    )
    learning_goal_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learning_goals.id"), nullable=False
    )
    material_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("materials.id"), nullable=True
    )
    source_type: Mapped[str] = mapped_column(String(16), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    source_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="pending", server_default="pending"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class StudyPlan(Base):
    """学习计划。同一 learner 最多一条 status=active。"""

    __tablename__ = "study_plans"
    __table_args__ = (
        Index("ix_study_plans_learner_status", "learner_id", "status"),
        Index(
            "uq_study_plans_one_active_per_learner",
            "learner_id",
            unique=True,
            sqlite_where=text("status = 'active'"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    learner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learners.id"), nullable=False
    )
    learning_goal_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learning_goals.id"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="draft", server_default="draft"
    )
    total_days: Mapped[int] = mapped_column(Integer, nullable=False)
    daily_practice_count: Mapped[int] = mapped_column(Integer, nullable=False)
    daily_exam_count: Mapped[int] = mapped_column(Integer, nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    abandoned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class PlanDay(Base):
    """计划日。"""

    __tablename__ = "plan_days"
    __table_args__ = (
        UniqueConstraint(
            "study_plan_id",
            "calendar_date",
            name="uq_plan_days_plan_calendar_date",
        ),
        Index("ix_plan_days_learner_calendar_date", "learner_id", "calendar_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    study_plan_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("study_plans.id"), nullable=False
    )
    learner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learners.id"), nullable=False
    )
    day_index: Mapped[int] = mapped_column(Integer, nullable=False)
    calendar_date: Mapped[date] = mapped_column(Date, nullable=False)
    knowledge_scope: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="not_started", server_default="not_started"
    )
    question_status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="pending", server_default="pending"
    )
    question_retry_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class KnowledgePoint(Base):
    """知识点。"""

    __tablename__ = "knowledge_points"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plan_day_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("plan_days.id"), nullable=False, index=True
    )
    knowledge_item_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("knowledge_items.id"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="generated", server_default="generated"
    )


class Question(Base):
    """题目。"""

    __tablename__ = "questions"
    __table_args__ = (Index("ix_questions_plan_day_usage", "plan_day_id", "usage"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plan_day_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("plan_days.id"), nullable=False
    )
    knowledge_point_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("knowledge_points.id"), nullable=False, index=True
    )
    usage: Mapped[str] = mapped_column(String(16), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    question_type: Mapped[str] = mapped_column(String(32), nullable=False)
    stem: Mapped[str] = mapped_column(Text, nullable=False)
    options_json: Mapped[str] = mapped_column(Text, nullable=False)
    correct_answer_json: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)


class PracticeSession(Base):
    """练习记录。每计划日最多一条。"""

    __tablename__ = "practice_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    learner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learners.id"), nullable=False, index=True
    )
    plan_day_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("plan_days.id"), nullable=False, unique=True
    )
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="in_progress", server_default="in_progress"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PracticeAnswer(Base):
    """练习作答。同一 session 内 question_id 唯一。"""

    __tablename__ = "practice_answers"
    __table_args__ = (
        UniqueConstraint("session_id", "question_id", name="uq_practice_answers_session_question"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("practice_sessions.id"), nullable=False, index=True
    )
    question_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("questions.id"), nullable=False
    )
    answer_json: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Exam(Base):
    """考试记录。"""

    __tablename__ = "exams"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    learner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learners.id"), nullable=False, index=True
    )
    plan_day_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("plan_days.id"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="in_progress", server_default="in_progress"
    )
    report_status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="pending", server_default="pending"
    )
    report_retry_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ExamAnswer(Base):
    """考试作答。"""

    __tablename__ = "exam_answers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    exam_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("exams.id"), nullable=False, index=True
    )
    question_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("questions.id"), nullable=False
    )
    answer_json: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)


class CheckinReport(Base):
    """打卡报告。每个计划日最多一份。"""

    __tablename__ = "checkin_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    learner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learners.id"), nullable=False, index=True
    )
    plan_day_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("plan_days.id"), nullable=False, unique=True
    )
    exam_id: Mapped[int] = mapped_column(Integer, ForeignKey("exams.id"), nullable=False)
    calendar_date: Mapped[date] = mapped_column(Date, nullable=False)
    accuracy_rate: Mapped[float] = mapped_column(Float, nullable=False)
    question_results_json: Mapped[str] = mapped_column(Text, nullable=False)
    weak_points_json: Mapped[str] = mapped_column(Text, nullable=False)
    tomorrow_preview: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class CheckinRecord(Base):
    """打卡记录。同一学习者同一自然日最多一次。"""

    __tablename__ = "checkin_records"
    __table_args__ = (
        UniqueConstraint(
            "learner_id",
            "calendar_date",
            name="uq_checkin_records_learner_calendar_date",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    learner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learners.id"), nullable=False
    )
    plan_day_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("plan_days.id"), nullable=False, index=True
    )
    calendar_date: Mapped[date] = mapped_column(Date, nullable=False)
    checkin_report_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("checkin_reports.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
