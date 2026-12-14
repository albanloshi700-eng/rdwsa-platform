import csv
import io
import uuid

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import CurrentUser, require
from app.models import Donation, Expense, Membership, Transaction
from app.schemas.content import DonationIn, ExpenseIn
from app.services import audit
from app.utils.errors import AppError, conflict, not_found
from app.utils.query import paginate, safe_cell

router = APIRouter(prefix="/finance", tags=["finance"])
manage = require("finance.manage")


def view(t: Transaction, reversed_ids: set) -> dict:
    key = t.donation_id or t.expense_id
    return {"id": t.id, "kind": t.kind, "amount": str(t.amount), "description": t.description,
            "occurred_on": t.occurred_on, "reversible": t.amount > 0 and key not in reversed_ids}


@router.get("")
def ledger(page: int = Query(1, ge=1), size: int = Query(25, ge=1, le=100), db: Session = Depends(get_db),
           user: CurrentUser = Depends(manage)):
    result = paginate(db, select(Transaction).order_by(Transaction.occurred_on.desc(), Transaction.id.desc()),
                      page, size)
    reversed_ids = {a or b for a, b in db.execute(select(Transaction.donation_id, Transaction.expense_id)
                                                  .where(Transaction.amount < 0))}
    result["items"] = [view(t, reversed_ids) for t in result["items"]]
    totals = dict(db.execute(select(Transaction.kind, func.sum(Transaction.amount)).group_by(Transaction.kind)).all())
    income, expense = totals.get("income", 0), totals.get("expense", 0)
    result["totals"] = {"income": str(income), "expense": str(expense), "balance": str(income - expense)}
    return result


@router.post("/donations", status_code=201)
def donation(body: DonationIn, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    member_id = None
    if body.member_code:
        member_id = db.scalar(select(Membership.id).where(Membership.member_code == body.member_code.upper()))
        if not member_id:
            raise AppError("No member has that member code", 404, "not_found")
    row = Donation(recorded_by=user.id, membership_id=member_id, **body.model_dump(exclude={"member_code"}))
    db.add(row)
    db.flush()
    db.add(Transaction(kind="income", amount=row.amount, description=f"Donation from {row.donor_name}",
                       donation_id=row.id, occurred_on=row.occurred_on, recorded_by=user.id))
    audit.record(db, user.id, "finance.donation_recorded", "donation", row.id)
    db.commit()
    return {"id": row.id}


@router.post("/expenses", status_code=201)
def expense(body: ExpenseIn, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    row = Expense(recorded_by=user.id, **body.model_dump())
    db.add(row)
    db.flush()
    db.add(Transaction(kind="expense", amount=row.amount, description=row.title, expense_id=row.id,
                       occurred_on=row.occurred_on, recorded_by=user.id))
    audit.record(db, user.id, "finance.expense_recorded", "expense", row.id)
    db.commit()
    return {"id": row.id}


@router.post("/transactions/{tx_id}/reverse", status_code=201)
def reverse(tx_id: int, db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    """The ledger is append-only, so a mistake is corrected with an equal negative entry."""
    original = db.get(Transaction, tx_id)
    if not original:
        raise not_found("Transaction")
    model, key = (Donation, original.donation_id) if original.donation_id else (Expense, original.expense_id)
    db.get(model, key, with_for_update=True)
    column = Transaction.donation_id if original.donation_id else Transaction.expense_id
    if original.amount < 0 or db.scalar(select(Transaction.id).where(column == key, Transaction.amount < 0)):
        raise conflict("This entry has already been reversed")
    db.add(Transaction(kind=original.kind, amount=-original.amount, description="Reversal: " + original.description,
                       donation_id=original.donation_id, expense_id=original.expense_id,
                       occurred_on=original.occurred_on, recorded_by=user.id))
    audit.record(db, user.id, "finance.entry_reversed", "transaction", tx_id)
    db.commit()
    return {"message": "Entry reversed"}


@router.get("/export.csv")
def export(db: Session = Depends(get_db), user: CurrentUser = Depends(manage)):
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["date", "kind", "description", "amount"])
    for t in db.scalars(select(Transaction).order_by(Transaction.occurred_on, Transaction.id)):
        w.writerow([t.occurred_on, t.kind, safe_cell(t.description), t.amount])
    return Response("﻿" + out.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=rdwsa-ledger.csv"})
