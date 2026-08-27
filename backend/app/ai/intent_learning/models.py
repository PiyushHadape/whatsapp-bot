"""SQLAlchemy models for the intent learning pipeline."""
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Float, Text, JSON, ForeignKey, Index, UniqueConstraint
from datetime import datetime
from ...database import Base


class IntentDefinition(Base):
    __tablename__ = "intent_definitions"
    id = Column(Integer, primary_key=True, index=True)
    bot_type = Column(String(50), nullable=False, index=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id", ondelete="SET NULL"), nullable=True, index=True)
    tag = Column(String(100), nullable=False, index=True)
    display_name = Column(String(200))
    description = Column(Text)
    is_system_intent = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    is_discovered = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint('bot_type', 'vendor_id', 'tag', name='uq_intent_scope_tag'),
        Index('ix_intent_scope', 'bot_type', 'vendor_id', 'is_active'),
    )


class IntentExample(Base):
    __tablename__ = "intent_examples"
    id = Column(Integer, primary_key=True, index=True)
    intent_definition_id = Column(Integer, ForeignKey("intent_definitions.id", ondelete="CASCADE"), nullable=False, index=True)
    bot_type = Column(String(50), nullable=False, index=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id", ondelete="SET NULL"), nullable=True, index=True)
    text = Column(Text, nullable=False)
    normalized_text = Column(Text)
    text_hash = Column(String(64), index=True)  # For dedup
    language = Column(String(20), default="en")
    source = Column(String(50), default="seed_json")  # seed_json, human_label, human_correction, approved_pseudo_label, imported, synthetic_variant
    is_approved = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_by_user_id = Column(Integer, nullable=True)
    source_message_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        Index('ix_example_scope', 'bot_type', 'vendor_id', 'is_approved', 'is_active'),
    )


class IntentObservation(Base):
    __tablename__ = "intent_observations"
    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(Integer, nullable=True, index=True)
    conversation_id = Column(Integer, nullable=True, index=True)
    user_id = Column(Integer, nullable=True)
    bot_type = Column(String(50), nullable=False)
    vendor_id = Column(Integer, nullable=True)
    raw_text = Column(Text, nullable=False)
    normalized_text = Column(Text)
    language = Column(String(20))
    predicted_intent = Column(String(100))
    predicted_confidence = Column(Float)
    prediction_margin = Column(Float, nullable=True)
    model_version_id = Column(Integer, nullable=True)
    is_action_intent = Column(Boolean, default=False)
    status = Column(String(20), default="unreviewed")  # unreviewed, accepted, corrected, ignored, candidate
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index('ix_obs_vendor_time', 'vendor_id', 'bot_type', 'created_at'),
        Index('ix_obs_status', 'status', 'bot_type'),
        Index('ix_obs_intent', 'predicted_intent', 'vendor_id'),
    )


class IntentFeedback(Base):
    __tablename__ = "intent_feedback"
    id = Column(Integer, primary_key=True, index=True)
    observation_id = Column(Integer, ForeignKey("intent_observations.id"), nullable=True)
    message_id = Column(Integer, nullable=True)
    vendor_id = Column(Integer, nullable=True)
    bot_type = Column(String(50), nullable=False)
    original_intent = Column(String(100))
    corrected_intent = Column(String(100))
    feedback_type = Column(String(50))  # admin_correction, user_correction, system_review, bulk_import
    notes = Column(Text)
    reviewer_user_id = Column(Integer, nullable=True)
    is_approved_for_training = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime, nullable=True)


class IntentModelVersion(Base):
    __tablename__ = "intent_model_versions"
    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(Integer, nullable=True)
    bot_type = Column(String(50), nullable=False)
    version_name = Column(String(100), nullable=False)
    parent_model_id = Column(Integer, nullable=True)
    artifact_path = Column(String(500))
    feature_config = Column(JSON)
    training_example_count = Column(Integer, default=0)
    validation_example_count = Column(Integer, default=0)
    metrics = Column(JSON)
    status = Column(String(20), default="training")  # training, candidate, active, rejected, retired, failed
    training_started_at = Column(DateTime)
    training_completed_at = Column(DateTime)
    promoted_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index('ix_model_scope_status', 'vendor_id', 'bot_type', 'status'),
    )


class IntentDiscoveryCandidate(Base):
    __tablename__ = "intent_discovery_candidates"
    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(Integer, nullable=True)
    bot_type = Column(String(50), nullable=False)
    cluster_key = Column(String(100))
    suggested_name = Column(String(200))
    suggested_description = Column(Text)
    representative_examples = Column(JSON)
    observation_ids = Column(JSON)
    cluster_size = Column(Integer, default=0)
    discovery_method = Column(String(50))
    status = Column(String(20), default="pending_review")  # pending_review, approved, rejected, merged
    reviewed_by_user_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    reviewed_at = Column(DateTime, nullable=True)
