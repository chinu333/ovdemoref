import datetime
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey, Enum
)
from sqlalchemy.orm import relationship
from database.connection import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    email = Column(String(150), nullable=False)
    role = Column(String(30), nullable=False)  # admin, leadership, om_processor, reviewer, contracts_admin
    region = Column(String(30), default="AMS")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True, autoincrement=True)
    sales_order_number = Column(String(20), unique=True, nullable=False, index=True)
    order_type = Column(String(30), nullable=False)  # Materials, Spares, Services
    customer_name = Column(String(200), nullable=False)
    customer_number = Column(String(30))
    po_number = Column(String(50))
    legal_entity = Column(String(100), default="3D Systems, Inc.")
    currency = Column(String(10), default="USD")
    price_list = Column(String(30), default="CorpUS")
    shipping_address = Column(Text)
    billing_address = Column(Text)
    end_user_address = Column(Text)
    payment_terms = Column(String(50), default="Net 30")
    incoterms = Column(String(20), default="FCA")
    freight_terms = Column(String(50))
    warehouse = Column(String(20))
    shipping_method = Column(String(50))
    shipment_priority = Column(String(20), default="Standard")
    subtotal = Column(Float, default=0.0)
    tax_amount = Column(Float, default=0.0)
    total_amount = Column(Float, default=0.0)
    status = Column(String(30), default="Draft")  # Draft, Pending Validation, Validated, Failed, Booked, Rejected
    validation_score = Column(Float, default=0.0)
    salesperson = Column(String(100))
    created_by = Column(String(50))
    reviewed_by = Column(String(50))
    region = Column(String(30), default="AMS")
    po_receipt_date = Column(DateTime)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    lines = relationship("OrderLine", back_populates="order", cascade="all, delete-orphan")
    validations = relationship("ValidationResult", back_populates="order", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="order", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="order", cascade="all, delete-orphan")


class OrderLine(Base):
    __tablename__ = "order_lines"
    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    line_number = Column(Integer, nullable=False)
    sku = Column(String(50), nullable=False)
    description = Column(String(300))
    quantity = Column(Float, default=1)
    unit_price = Column(Float, default=0.0)
    discount_percent = Column(Float, default=0.0)
    line_total = Column(Float, default=0.0)
    line_type = Column(String(50))
    accounting_rule = Column(String(50))
    service_start_date = Column(DateTime)
    service_end_date = Column(DateTime)
    service_duration = Column(Integer)
    service_period = Column(String(20))
    shipping_date = Column(DateTime)
    request_date = Column(DateTime)
    tax_code = Column(String(20))
    fulfillment_set = Column(Integer)

    order = relationship("Order", back_populates="lines")


class ValidationResult(Base):
    __tablename__ = "validation_results"
    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    check_category = Column(String(30), nullable=False)  # Preliminary, Header, Line, Subtotal, Final
    check_name = Column(String(100), nullable=False)
    check_description = Column(Text)
    status = Column(String(20), nullable=False)  # Pass, Fail, Warning, N/A
    explanation = Column(Text)
    validated_at = Column(DateTime, default=datetime.datetime.utcnow)
    validated_by = Column(String(50))

    order = relationship("Order", back_populates="validations")


class Document(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=True)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_type = Column(String(20))  # PO, Quote, SOA, DAF, ClarificationLetter, Approval, PaymentReceipt
    file_size = Column(Integer)
    uploaded_at = Column(DateTime, default=datetime.datetime.utcnow)
    uploaded_by = Column(String(50))

    order = relationship("Order", back_populates="documents")


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=True)
    action = Column(String(50), nullable=False)
    details = Column(Text)
    performed_by = Column(String(50))
    performed_at = Column(DateTime, default=datetime.datetime.utcnow)

    order = relationship("Order", back_populates="audit_logs")
