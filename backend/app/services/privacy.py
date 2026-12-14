"""The single place that decides which member fields a viewer may receive."""
from app.models import Membership
from app.services.storage import storage

PUBLIC, MEMBER, OWNER = "public", "member", "owner"


def allowed(visibility: str, level: str) -> bool:
    return level == OWNER or visibility == "public" or (visibility == "members" and level == MEMBER)


def contact_for(m: Membership, level: str) -> dict:
    """Fields the viewer may not see are omitted entirely, never sent blank-but-hidden."""
    c = m.contact
    if c is None:
        return {}
    return {f: getattr(c, f) for f in ("email", "phone", "address")
            if getattr(c, f) and allowed(getattr(c, f + "_visibility"), level)}


def directory_cards(members: list[Membership], level: str) -> list[dict]:
    photos = storage.signed_urls([m.photo_path for m in members
                                  if m.photo_path and allowed(m.photo_visibility, level)])
    out = []
    for m in members:
        card = {"id": str(m.id), "full_name": m.full_name, "university": m.university, "department": m.department,
                "batch": m.batch, "graduation_year": m.graduation_year, "profession": m.profession}
        if allowed(m.organization_visibility, level):
            card["organization"] = m.organization
        if m.photo_path in photos and allowed(m.photo_visibility, level):
            card["photo_url"] = photos[m.photo_path]
        out.append(card)
    return out
