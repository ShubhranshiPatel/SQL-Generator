from __future__ import annotations

import re

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.db.models import BusinessRule, User
from backend.schemas.rules import BusinessRuleCreate
from backend.services.common import tokenize


SAFE_RULE_EXPRESSION = re.compile(r"^[A-Za-z0-9_+\-*/().\s]+$")


class BusinessRuleService:
    @staticmethod
    def list_rules(db: Session) -> list[BusinessRule]:
        return db.query(BusinessRule).order_by(BusinessRule.name.asc()).all()

    @staticmethod
    def create_rule(db: Session, payload: BusinessRuleCreate, created_by: User) -> BusinessRule:
        if not SAFE_RULE_EXPRESSION.match(payload.sql_expression.strip()):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Rule expression contains unsupported characters.",
            )
        existing = db.query(BusinessRule).filter(BusinessRule.name == payload.name.lower()).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A rule with this name already exists.",
            )
        rule = BusinessRule(
            name=payload.name.lower(),
            description=payload.description,
            sql_expression=payload.sql_expression,
            synonyms=[syn.lower() for syn in payload.synonyms],
            created_by_id=created_by.id,
        )
        db.add(rule)
        db.commit()
        db.refresh(rule)
        return rule

    @staticmethod
    def match_rules(question: str, rules: list[BusinessRule]) -> list[BusinessRule]:
        question_tokens = set(tokenize(question))
        matched: list[BusinessRule] = []
        for rule in rules:
            synonyms = set(rule.synonyms or [])
            if rule.name in question_tokens or question_tokens & synonyms:
                matched.append(rule)
        return matched

    @staticmethod
    def quote_rule_expression(expression: str, available_columns: list[str]) -> str:
        quoted = expression
        for column in sorted(available_columns, key=len, reverse=True):
            quoted = re.sub(
                rf"\b{re.escape(column)}\b",
                f'"{column}"',
                quoted,
            )
        return quoted
