from sqlalchemy import Column, Integer, String, Text, DateTime, Date, ForeignKey, Boolean, DECIMAL
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(Text, nullable=False)
    role = Column(String(20), nullable=False, default="applicant")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=False), server_default=func.now())

    applicant = relationship("Applicant", uselist=False, back_populates="user")
    # Убрал: verified_documents, так как в таблице application_documents нет verified_by


class Applicant(Base):
    __tablename__ = "applicants"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    last_name = Column(String(100), nullable=False)
    first_name = Column(String(100), nullable=False)
    patronymic = Column(String(100))
    phone = Column(String(20))
    address = Column(Text)
    birth_date = Column(Date)
    # Убрал: created_at, так как его нет в таблице БД

    user = relationship("User", back_populates="applicant")
    applications = relationship("Application", back_populates="applicant")
    notifications = relationship("Notification", back_populates="applicant")


class EducationalProgram(Base):
    __tablename__ = "educational_programs"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    faculty = Column(String(255), nullable=False)
    study_form = Column(String(20), default="full_time")
    available_places = Column(Integer, default=25)

    applications = relationship("Application", back_populates="program")


class Status(Base):
    __tablename__ = "statuses"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False)
    description = Column(String(255), nullable=False)
    # Убрал: is_terminal, color, step_order

    applications = relationship("Application", back_populates="status")


class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, index=True)
    application_number = Column(String(50), unique=True, nullable=False)
    applicant_id = Column(Integer, ForeignKey("applicants.id", ondelete="CASCADE"), nullable=False)
    program_id = Column(Integer, ForeignKey("educational_programs.id"), nullable=False)
    status_id = Column(Integer, ForeignKey("statuses.id"), nullable=False)
    submission_date = Column(DateTime(timezone=False))
    priority = Column(Integer, default=1)
    exam_score = Column(DECIMAL(4, 1))
    created_at = Column(DateTime(timezone=False), server_default=func.now())
    # Убрал: comment, updated_at

    applicant = relationship("Applicant", back_populates="applications")
    program = relationship("EducationalProgram", back_populates="applications")
    status = relationship("Status", back_populates="applications")
    documents = relationship("ApplicationDocument", back_populates="application")
    student_record = relationship("StudentRecord", uselist=False, back_populates="application")
    notifications = relationship("Notification", back_populates="application")


class ApplicationDocument(Base):
    __tablename__ = "application_documents"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id", ondelete="CASCADE"), nullable=False)
    document_type = Column(String(50), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    verification_status = Column(String(20), default="pending")
    uploaded_at = Column(DateTime(timezone=False), server_default=func.now())
    # Убрал: file_size, mime_type, verified_by, verification_comment

    application = relationship("Application", back_populates="documents")
    # Убрал: verified_by_user


class StudentRecord(Base):
    __tablename__ = "student_records"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id"), unique=True, nullable=False)
    student_id_number = Column(String(50), unique=True, nullable=False)
    enrollment_order_number = Column(String(100))
    enrollment_date = Column(Date)
    group_number = Column(String(20))
    created_at = Column(DateTime(timezone=False), server_default=func.now())
    # Убрал: record_data, is_active, updated_at, archived_at

    application = relationship("Application", back_populates="student_record")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    applicant_id = Column(Integer, ForeignKey("applicants.id", ondelete="CASCADE"), nullable=False)
    application_id = Column(Integer, ForeignKey("applications.id", ondelete="CASCADE"))
    type = Column(String(30), nullable=False)
    title = Column(String(255))
    message = Column(Text, nullable=False)
    sent_at = Column(DateTime(timezone=False), server_default=func.now())
    # Убрал: channel, is_read, notification_data

    applicant = relationship("Applicant", back_populates="notifications")
    application = relationship("Application", back_populates="notifications")

