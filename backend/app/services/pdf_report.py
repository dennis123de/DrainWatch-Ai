"""Minimal dependency-free PDF generator for crew cleanup reports (STR-03)."""

from datetime import UTC, datetime

from app.models import CleanupJob, Drain


def _pdf_escape(text: str) -> str:
    ascii_text = text.encode("latin-1", "replace").decode("latin-1")
    return ascii_text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _build_pdf_from_lines(lines: list[str]) -> bytes:
    """Render plain text lines into a valid single/multi-page PDF 1.4 document."""
    lines_per_page = 46
    pages = [lines[i : i + lines_per_page] for i in range(0, max(1, len(lines)), lines_per_page)]

    objects: list[bytes] = []
    # 1: Catalog, 2: Pages, 3: Font
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    page_obj_nums: list[int] = []
    # Reserve slot 2 for Pages
    objects.append(b"")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    for page_lines in pages:
        content_ops = ["BT", "/F1 10 Tf", "50 750 Td", "14 TL"]
        for idx, line in enumerate(page_lines):
            escaped = _pdf_escape(line)
            if idx == 0:
                content_ops.append(f"({escaped}) Tj")
            else:
                content_ops.append(f"T* ({escaped}) Tj")
        content_ops.append("ET")
        stream_bytes = "\n".join(content_ops).encode("latin-1")
        content_obj_num = len(objects) + 1
        objects.append(
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream"
        )
        page_obj_num = len(objects) + 1
        page_obj_nums.append(page_obj_num)
        objects.append(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_obj_num} 0 R >>"
            ).encode("ascii")
        )

    kids = " ".join(f"{n} 0 R" for n in page_obj_nums)
    objects[1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_obj_nums)} >>".encode("ascii")

    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for idx, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{idx} 0 obj\n".encode("ascii"))
        out.extend(body)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        out.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    out.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(out)


def build_cleanup_report_pdf(
    drains: list[Drain],
    jobs: list[CleanupJob],
    *,
    demo_mode: str,
) -> bytes:
    """Build a downloadable PDF summary of drain priorities and cleanup verification."""
    now_str = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    drain_by_id = {d.id: d for d in drains}
    cleared = sum(1 for d in drains if d.status == "cleared")
    verified_jobs = sum(1 for j in jobs if j.verified)
    review_jobs = sum(1 for j in jobs if j.status == "needs_review")

    lines = [
        "DrainWatch AI - Crew Cleanup & Verification Report",
        f"Generated: {now_str} | Mode: {demo_mode}",
        "Note: Risk and homes-exposed figures are heuristic estimates, not hydraulic models.",
        "-" * 78,
        (
            f"Summary: {len(drains)} visible drains | {cleared} cleared | {len(jobs)} cleanup jobs "
            f"({verified_jobs} verified, {review_jobs} needs review)"
        ),
        "",
        "CLEANUP JOBS & VERIFICATION STATUS:",
    ]
    if not jobs:
        lines.append("  No cleanup jobs recorded yet.")
    else:
        for job in jobs[:25]:
            drain = drain_by_id.get(job.drain_id)
            label = (drain.name or drain.id) if drain else job.drain_id
            v_text = "VERIFIED" if job.verified else job.status.upper()
            crew = job.crew_name or "Unassigned"
            lines.append(f"  - [{job.id}] {label[:34]} | {crew} | {v_text}")

    lines.extend(["", "TOP PRIORITY DRAINS (BY EXPOSURE & SEVERITY):"])
    top_drains = sorted(
        drains,
        key=lambda d: (0.0 if d.status == "cleared" else (d.severity or 0.0)) * max(d.criticality, 0.1),
        reverse=True,
    )[:15]
    for idx, d in enumerate(top_drains, start=1):
        name = (d.name or d.id)[:32]
        sev = 0 if d.status == "cleared" else round(d.severity or 0)
        lines.append(
            f"  {idx:2d}. {name:32s} | {d.status:10s} | sev {sev:3d}/100 | ~{d.homes_exposed} homes"
        )

    return _build_pdf_from_lines(lines)
