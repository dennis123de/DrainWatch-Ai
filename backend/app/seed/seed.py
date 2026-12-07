"""Database seed script using sample GeoJSON data."""

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.db import SessionLocal, init_db
from app.models import Crew, Drain
from app.services.geo_loader import load_drains_geojson


def seed_database(db: Session, force: bool = False) -> int:
    """Seed drains and default crews from geo_loader if empty (or when force=True)."""
    if not force and db.query(Drain).count() > 0:
        return 0

    if force:
        db.query(Drain).delete()
        db.query(Crew).delete()
        db.commit()

    geojson = load_drains_geojson()
    count = 0
    for feat in geojson.get("features", []):
        props = feat.get("properties", {})
        coords = feat.get("geometry", {}).get("coordinates", [0.0, 0.0])
        last_rep = props.get("last_report_at")
        parsed_dt = (
            datetime.fromisoformat(last_rep)
            if isinstance(last_rep, str)
            else datetime.now(UTC)
        )
        drain = Drain(
            id=props["id"],
            lon=float(coords[0]),
            lat=float(coords[1]),
            name=props.get("name"),
            catchment_id=props.get("catchment_id"),
            severity=props.get("severity"),
            blockage_type=props.get("blockage_type", "none"),
            confidence=float(props.get("confidence", 0.0)),
            homes_exposed=int(props.get("homes_exposed", 0)),
            criticality=float(props.get("criticality", 0.0)),
            status=props.get("status", "reported"),
            last_report_at=parsed_dt,
            mock=bool(props.get("mock", True)),
        )
        db.add(drain)
        count += 1

    for idx in range(1, 4):
        db.add(Crew(id=f"CREW-{idx}", name=f"Crew {idx}", active=True))

    db.commit()
    return count


def main() -> None:
    init_db()
    with SessionLocal() as db:
        added = seed_database(db, force=False)
        print(f"Seeded {added} drains.")


if __name__ == "__main__":
    main()
