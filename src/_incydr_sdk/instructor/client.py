from itertools import count
from typing import Iterator
from typing import List
from typing import Union

from _incydr_sdk.enums import SortDirection
from _incydr_sdk.enums.instructor import LessonCategory
from _incydr_sdk.enums.instructor import NotificationSortField
from _incydr_sdk.enums.instructor import ViewState
from _incydr_sdk.instructor.models import InstructorLesson
from _incydr_sdk.instructor.models import LessonNotificationDetails
from _incydr_sdk.instructor.models import LessonNotificationsPage
from _incydr_sdk.instructor.models import QueryLessonNotificationsRequest


class InstructorClient:
    def __init__(self, parent):
        self._parent = parent
        self._v1 = None

    @property
    def v1(self):
        if self._v1 is None:
            self._v1 = InstructorV1(self._parent)
        return self._v1


class InstructorV1:
    """
    Client for `/v1/instructor` endpoints.

    Usage example:

        >>> import incydr
        >>> client = incydr.Client(**kwargs)
        >>> client.instructor.v1.get_lesson("lesson-id")
    """

    def __init__(self, parent):
        self._parent = parent

    def get_lesson(self, lesson_id: str) -> InstructorLesson:
        """
        Get details for a single Instructor lesson.

        **Parameters**:

        * **lesson_id**: `str` (required) - The unique ID of the lesson to retrieve.

        **Returns**: An [`InstructorLesson`][instructorlesson-model] object.
        """
        response = self._parent.session.get(f"/v1/instructor/lesson/{lesson_id}")
        return InstructorLesson.parse_response(response)

    def get_page(
        self,
        actor_id: str = None,
        lesson_id: str = None,
        lesson_category: Union[LessonCategory, List[LessonCategory]] = None,
        state: Union[ViewState, List[ViewState]] = None,
        expires_before: int = None,
        expires_on_or_after: int = None,
        sent_before: int = None,
        sent_on_or_after: int = None,
        order_by: NotificationSortField = None,
        sort_direction: Union[SortDirection, str] = None,
        page_num: int = 1,
        page_size: int = None,
    ) -> LessonNotificationsPage:
        """
        Get a page of Instructor lesson notifications.

        Filter results by passing the appropriate parameters:

        **Parameters**:

        * **actor_id**: `str` - Filter notifications to this actor ID.
        * **lesson_id**: `str` - Filter notifications to this lesson ID.
        * **lesson_category**: `LessonCategory | List[LessonCategory]` - Filter by one or more lesson categories.
        * **state**: `ViewState | List[ViewState]` - Filter by one or more notification view states.
        * **expires_before**: `int` - Filter to notifications expiring before this epoch timestamp.
        * **expires_on_or_after**: `int` - Filter to notifications expiring on or after this epoch timestamp.
        * **sent_before**: `int` - Filter to notifications sent before this epoch timestamp.
        * **sent_on_or_after**: `int` - Filter to notifications sent on or after this epoch timestamp.
        * **order_by**: `NotificationSortField` - The field by which to sort returned notifications.
        * **sort_direction**: `SortDirection | str` - Sort order (`ASC` or `DESC`).
        * **page_num**: `int` - Page number for results, starting at 1.
        * **page_size**: `int` - Max number of results to return per page. Defaults to the client's `page_size` setting.

        **Returns**: A [`LessonNotificationsPage`][lessonnotificationspage-model] object.
        """
        page_size = page_size or self._parent.settings.page_size
        categories = (
            [lesson_category] if isinstance(lesson_category, str) else lesson_category
        )
        states = [state] if isinstance(state, str) else state
        # Instructor expects uppercase ASC/DESC while the shared SortDirection enum uses lowercase values.
        normalized_sort_direction = (
            SortDirection(sort_direction.lower()).value.upper()
            if sort_direction is not None
            else None
        )
        data = QueryLessonNotificationsRequest(
            actor_id=actor_id,
            lesson_id=lesson_id,
            lesson_category=categories,
            state=states,
            expires_before=expires_before,
            expires_on_or_after=expires_on_or_after,
            sent_before=sent_before,
            sent_on_or_after=sent_on_or_after,
            order_by=order_by,
            sort_direction=normalized_sort_direction,
            page=page_num,
            page_size=page_size,
        )
        response = self._parent.session.get(
            "/v1/instructor/notification", params=data.model_dump(exclude_none=True)
        )
        return LessonNotificationsPage.parse_response(response)

    def iter_all(
        self,
        actor_id: str = None,
        lesson_id: str = None,
        lesson_category: Union[LessonCategory, List[LessonCategory]] = None,
        state: Union[ViewState, List[ViewState]] = None,
        expires_before: int = None,
        expires_on_or_after: int = None,
        sent_before: int = None,
        sent_on_or_after: int = None,
        order_by: NotificationSortField = None,
        sort_direction: Union[SortDirection, str] = None,
        page_size: int = None,
    ) -> Iterator[LessonNotificationDetails]:
        """
        Iterate over all Instructor lesson notifications matching the given filters.

        Accepts the same parameters as `.get_page()` except `page_num`.

        **Returns**: A generator yielding individual [`LessonNotificationDetails`][lessonnotificationdetails-model] objects.
        """
        page_size = page_size or self._parent.settings.page_size
        yielded = 0
        for page_num in count(1):
            page = self.get_page(
                actor_id=actor_id,
                lesson_id=lesson_id,
                lesson_category=lesson_category,
                state=state,
                expires_before=expires_before,
                expires_on_or_after=expires_on_or_after,
                sent_before=sent_before,
                sent_on_or_after=sent_on_or_after,
                order_by=order_by,
                sort_direction=sort_direction,
                page_num=page_num,
                page_size=page_size,
            )
            yield from page.notifications
            yielded += len(page.notifications)
            if (
                len(page.notifications) < page_size
                or yielded >= page.total_notifications
            ):
                break
