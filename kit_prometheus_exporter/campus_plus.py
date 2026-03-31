from datetime import datetime, timezone
from typing import Any, List, Optional, Literal
import requests
from pydantic import UUID4, BaseModel
from prometheus_client.core import GaugeMetricFamily, InfoMetricFamily

URL = "https://plus.campus.kit.edu/api/signmeup/procedures"


class Group(BaseModel):
    id: int
    name: str
    shortName: str


class Procedure(BaseModel):
    id: int
    access: Optional[Any]
    allocationType: Literal[
        "FirstComeFirstServed", "Lottery", "Manual", "Optimization", "SportRanking"
    ]
    campusEventCourseNumber: Optional[Any]
    caption: Optional[str]
    disableWaitlist: bool
    enableFeeManagement: bool
    eventType: Literal[
        "Appointment",
        "Course",
        "Lecture",
        "Other",
        "Practical",
        "Review",
        "Seminar",
        "Tutorial",
        "Workshop",
    ]
    firstDrawDone: bool
    groups: List[Group]
    hasMissingRequiredFields: bool
    headings: List[int]
    isEditable: bool
    isOwner: bool
    name: str
    placesNumber: int
    ratingType: Literal["None", "Selection", "Stars"]
    registrationEnd: Optional[datetime]
    registrationStart: Optional[datetime]
    registrations: int
    restrictionDegree: Optional[int]
    state: int
    termId: UUID4
    usage: int
    userRegId: Optional[int]
    userRegState: Optional[int]
    visibility: Optional[Any]


class Procedures(BaseModel):
    procedures: list[Procedure]


def get_procedures() -> Procedures:
    response = requests.get(URL)

    response.raise_for_status()

    return Procedures.model_validate(response.json())


def dt_to_unix(value: Optional[datetime]) -> Optional[float]:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.timestamp()


def bool_to_float(value: bool) -> float:
    return 1.0 if value else 0.0


class ProceduresCollector:
    def collect(self):
        data = get_procedures()

        base_labels = ["procedure_id", "procedure_name", "term_id"]

        registrations = GaugeMetricFamily(
            "procedure_registrations",
            "Current number of registrations",
            labels=base_labels,
        )

        registration_start = GaugeMetricFamily(
            "procedure_registration_start_timestamp_seconds",
            "Registration start as Unix timestamp",
            labels=base_labels,
        )
        registration_end = GaugeMetricFamily(
            "procedure_registration_end_timestamp_seconds",
            "Registration end as Unix timestamp",
            labels=base_labels,
        )

        disable_waitlist = GaugeMetricFamily(
            "procedure_disable_waitlist",
            "Whether waitlist is disabled",
            labels=base_labels,
        )
        first_draw_done = GaugeMetricFamily(
            "procedure_first_draw_done",
            "Whether the first draw has been completed",
            labels=base_labels,
        )
        missing_required = GaugeMetricFamily(
            "procedure_has_missing_required_fields",
            "Whether required fields are missing",
            labels=base_labels,
        )
        is_owner = GaugeMetricFamily(
            "procedure_is_owner",
            "Whether the current user is the owner",
            labels=base_labels,
        )

        restriction_degree = GaugeMetricFamily(
            "procedure_restriction_degree",
            "Restriction degree if present",
            labels=base_labels,
        )

        procedure_info = InfoMetricFamily(
            "procedure",
            "Static/categorical information about a procedure",
            labels=["procedure_id"],
        )

        # Presence metric for each heading value attached to a procedure
        procedure_heading = GaugeMetricFamily(
            "procedure_heading",
            "Procedure has this heading",
            labels=["procedure_id", "procedure_name", "term_id", "heading_id"],
        )

        # Presence metric for each group attached to a procedure
        procedure_group = GaugeMetricFamily(
            "procedure_group",
            "Procedure has this group",
            labels=[
                "procedure_id",
                "procedure_name",
                "term_id",
                "group_id",
                "group_name",
                "group_short_name",
            ],
        )

        for p in data.procedures:
            labels = [str(p.id), p.name, str(p.termId)]

            registrations.add_metric(labels, float(p.registrations))

            disable_waitlist.add_metric(labels, bool_to_float(p.disableWaitlist))
            first_draw_done.add_metric(labels, bool_to_float(p.firstDrawDone))
            missing_required.add_metric(
                labels, bool_to_float(p.hasMissingRequiredFields)
            )
            is_owner.add_metric(labels, bool_to_float(p.isOwner))

            if p.registrationStart is not None:
                ts = dt_to_unix(p.registrationStart)
                if ts is not None:
                    registration_start.add_metric(labels, ts)

            if p.registrationEnd is not None:
                ts = dt_to_unix(p.registrationEnd)
                if ts is not None:
                    registration_end.add_metric(labels, ts)

            if p.restrictionDegree is not None:
                restriction_degree.add_metric(labels, float(p.restrictionDegree))

            procedure_info.add_metric(
                [str(p.id)],
                {
                    "name": p.name,
                    "allocation_type": p.allocationType,
                    "event_type": p.eventType,
                    "rating_type": p.ratingType,
                    "term_id": str(p.termId),
                    "caption": p.caption or "",
                },
            )

            for heading in p.headings:
                procedure_heading.add_metric(
                    [str(p.id), p.name, str(p.termId), str(heading)],
                    1.0,
                )

            for g in p.groups:
                procedure_group.add_metric(
                    [
                        str(p.id),
                        p.name,
                        str(p.termId),
                        str(g.id),
                        g.name,
                        g.shortName,
                    ],
                    1.0,
                )

        yield registrations
        yield registration_start
        yield registration_end
        yield disable_waitlist
        yield first_draw_done
        yield missing_required
        yield is_owner
        yield restriction_degree
        yield procedure_info
        yield procedure_heading
        yield procedure_group
