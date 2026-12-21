from typing import Optional
from typing import Tuple

import click
from rich.panel import Panel

from _incydr_cli import console
from _incydr_cli import logging_options
from _incydr_cli import render
from _incydr_cli.cmds.options.output_options import columns_option
from _incydr_cli.cmds.options.output_options import single_format_option
from _incydr_cli.cmds.options.output_options import SingleFormat
from _incydr_cli.cmds.options.output_options import table_format_option
from _incydr_cli.cmds.options.output_options import TableFormat
from _incydr_cli.core import IncydrCommand
from _incydr_cli.core import IncydrGroup
from _incydr_sdk.core.client import Client
from _incydr_sdk.enums.instructor import LessonCategory
from _incydr_sdk.enums.instructor import NotificationSortField
from _incydr_sdk.enums.instructor import ViewState
from _incydr_sdk.instructor.models import LessonNotificationDetails
from _incydr_sdk.utils import model_as_card


@click.group(cls=IncydrGroup)
@logging_options
def instructor():
    """View Instructor lessons and lesson notifications."""


@instructor.command("show-lesson", cls=IncydrCommand)
@click.argument("lesson_id")
@single_format_option
@logging_options
def show_lesson(lesson_id: str, format_: SingleFormat):
    """
    Show details for an Instructor lesson.
    """
    client = Client()
    lesson = client.instructor.v1.get_lesson(lesson_id)

    if format_ == SingleFormat.rich and client.settings.use_rich:
        console.print(Panel.fit(model_as_card(lesson), title=f"Lesson: {lesson.id}"))
    elif format_ == SingleFormat.json_pretty:
        console.print_json(lesson.json())
    else:
        click.echo(lesson.json())


@instructor.command("list-notifications", cls=IncydrCommand)
@click.option("--actor-id", default=None, help="Filter notifications by actor ID.")
@click.option("--lesson-id", default=None, help="Filter notifications by lesson ID.")
@click.option(
    "--lesson-category",
    multiple=True,
    type=click.Choice([c.value for c in LessonCategory]),
    help="Filter by lesson category. Repeat option to specify multiple values.",
)
@click.option(
    "--state",
    multiple=True,
    type=click.Choice([s.value for s in ViewState]),
    help="Filter by notification view state. Repeat option to specify multiple values.",
)
@click.option(
    "--expires-before",
    type=int,
    default=None,
    help="Filter to notifications expiring before this epoch timestamp.",
)
@click.option(
    "--expires-on-or-after",
    type=int,
    default=None,
    help="Filter to notifications expiring on or after this epoch timestamp.",
)
@click.option(
    "--sent-before",
    type=int,
    default=None,
    help="Filter to notifications sent before this epoch timestamp.",
)
@click.option(
    "--sent-on-or-after",
    type=int,
    default=None,
    help="Filter to notifications sent on or after this epoch timestamp.",
)
@click.option(
    "--order-by",
    type=click.Choice([f.value for f in NotificationSortField]),
    default=None,
    help="Field by which to sort returned notifications.",
)
@click.option(
    "--sort-direction",
    type=click.Choice(["ASC", "DESC"], case_sensitive=False),
    default=None,
    help="Sort order: 'ASC' or 'DESC'.",
)
@table_format_option
@columns_option
@logging_options
def list_notifications(
    actor_id: Optional[str],
    lesson_id: Optional[str],
    lesson_category: Tuple[str, ...],
    state: Tuple[str, ...],
    expires_before: Optional[int],
    expires_on_or_after: Optional[int],
    sent_before: Optional[int],
    sent_on_or_after: Optional[int],
    order_by: Optional[str],
    sort_direction: Optional[str],
    format_: Optional[TableFormat] = None,
    columns: Optional[str] = None,
):
    """
    List Instructor lesson notifications.
    """
    client = Client()
    notifications = client.instructor.v1.iter_all(
        actor_id=actor_id,
        lesson_id=lesson_id,
        lesson_category=list(lesson_category) or None,
        state=list(state) or None,
        expires_before=expires_before,
        expires_on_or_after=expires_on_or_after,
        sent_before=sent_before,
        sent_on_or_after=sent_on_or_after,
        order_by=order_by,
        sort_direction=sort_direction,
    )

    if format_ == TableFormat.table:
        columns = columns or [
            "notification_id",
            "actor_name",
            "time_of_notification",
            "originating_method",
            "sent_via",
            "notification_status",
            "view_info.lesson_title",
            "view_info.lesson_category",
            "view_info.view_state",
        ]
        render.table(
            LessonNotificationDetails,
            notifications,
            columns=columns,
            flat=True,
        )
    elif format_ == TableFormat.csv:
        render.csv(
            LessonNotificationDetails,
            notifications,
            columns=columns,
            flat=True,
        )
    else:
        printed = False
        for notification in notifications:
            printed = True
            if format_ == TableFormat.json_pretty:
                console.print_json(notification.json())
            else:
                click.echo(notification.json())
        if not printed:
            console.print("No results found.")
