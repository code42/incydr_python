from datetime import datetime
from typing import List
from typing import Optional

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field

from _incydr_sdk.core.models import Model
from _incydr_sdk.core.models import ResponseModel
from _incydr_sdk.enums.instructor import LessonCategory
from _incydr_sdk.enums.instructor import LessonMutablePath
from _incydr_sdk.enums.instructor import LessonNotificationStatus
from _incydr_sdk.enums.instructor import MessagingMethod
from _incydr_sdk.enums.instructor import NotificationSortField
from _incydr_sdk.enums.instructor import OriginatingMethod
from _incydr_sdk.enums.instructor import ViewState


class InstructorLesson(ResponseModel):
    """
    A model representing an Instructor lesson's details.

    **Fields**:

    * **id**: `str` - The unique ID of the lesson.
    * **name**: `Optional[str]` - The name of the lesson.
    * **description**: `Optional[str]` - The description of the lesson.
    * **category**: `Optional[LessonCategory]` - The category of the lesson.
    * **video_url**: `Optional[str]` - The URL of the lesson video.
    * **thumbnail_url**: `Optional[str]` - The URL of the lesson thumbnail image.
    * **email_subject**: `Optional[str]` - The subject line used when emailing the lesson.
    * **email_message**: `Optional[str]` - The body message used when emailing the lesson.
    * **customized_paths**: `List[LessonMutablePath]` - The fields of the lesson that have been customized.
    * **last_modified_at**: `Optional[datetime]` - The timestamp when the lesson was last modified.
    * **last_modified_by**: `Optional[str]` - The identifier of the user who last modified the lesson.
    * **created_at**: `Optional[datetime]` - The timestamp when the lesson was created.
    * **created_by**: `Optional[str]` - The identifier of the user who created the lesson.
    * **eligible_for_tracking**: `bool` - Whether the lesson is eligible for view tracking.
    """

    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[LessonCategory] = None
    video_url: Optional[str] = Field(None, alias="videoUrl")
    thumbnail_url: Optional[str] = Field(None, alias="thumbnailUrl")
    email_subject: Optional[str] = Field(None, alias="emailSubject")
    email_message: Optional[str] = Field(None, alias="emailMessage")
    id: str
    customized_paths: List[LessonMutablePath] = Field(
        default_factory=list, alias="customizedPaths"
    )
    last_modified_at: Optional[datetime] = Field(None, alias="lastModifiedAt")
    last_modified_by: Optional[str] = Field(None, alias="lastModifiedBy")
    created_at: Optional[datetime] = Field(None, alias="createdAt")
    created_by: Optional[str] = Field(None, alias="createdBy")
    eligible_for_tracking: bool = Field(alias="eligibleForTracking")


class ViewInfo(Model):
    """
    A model representing view tracking details for a lesson notification.

    **Fields**:

    * **video_url**: `Optional[str]` - The URL of the lesson video.
    * **thumbnail_url**: `Optional[str]` - The URL of the lesson thumbnail image.
    * **lesson_id**: `Optional[str]` - The unique ID of the lesson.
    * **lesson_title**: `Optional[str]` - The title of the lesson.
    * **lesson_category**: `Optional[LessonCategory]` - The category of the lesson.
    * **expires**: `Optional[int]` - Expiration timestamp for the lesson link.
    * **view_state**: `Optional[ViewState]` - Current view state for the lesson notification.
    * **watched_time**: `Optional[int]` - Timestamp indicating when the lesson was watched.
    """

    video_url: Optional[str] = Field(None, alias="videoUrl")
    thumbnail_url: Optional[str] = Field(None, alias="thumbnailUrl")
    lesson_id: Optional[str] = Field(None, alias="lessonId")
    lesson_title: Optional[str] = Field(None, alias="lessonTitle")
    lesson_category: Optional[LessonCategory] = Field(None, alias="lessonCategory")
    expires: Optional[int] = None
    view_state: Optional[ViewState] = Field(None, alias="viewState")
    watched_time: Optional[int] = Field(None, alias="watchedTime")


class LessonNotificationDetails(Model):
    """
    A model representing details for a single Instructor lesson notification.

    **Fields**:

    * **notification_id**: `str` - The unique ID of the notification.
    * **actor_id**: `Optional[str]` - The ID of the actor who received the notification.
    * **actor_name**: `str` - The name of the actor who received the notification.
    * **time_of_notification**: `datetime` - The timestamp when the notification was sent.
    * **originating_method**: `OriginatingMethod` - How the notification was triggered.
    * **sent_via**: `MessagingMethod` - The delivery channel used for the notification.
    * **notification_status**: `LessonNotificationStatus` - The delivery status of the notification.
    * **notification_status_details**: `Optional[str]` - Additional details about the delivery status.
    * **responding_actor**: `str` - The name of the actor or system that initiated the notification.
    * **responding_actor_id**: `str` - The ID of the actor or system that initiated the notification.
    * **originating_event_id**: `str` - The ID of the event that triggered the notification.
    * **sent_from**: `str` - The sender address or identifier for the notification.
    * **view_info**: `Optional[ViewInfo]` - View tracking details associated with the notification.
    """

    notification_id: str = Field(alias="notificationId")
    actor_id: Optional[str] = Field(None, alias="actorId")
    actor_name: str = Field(alias="actorName")
    time_of_notification: datetime = Field(alias="timeOfNotification")
    originating_method: OriginatingMethod = Field(alias="originatingMethod")
    sent_via: MessagingMethod = Field(alias="sentVia")
    notification_status: LessonNotificationStatus = Field(alias="notificationStatus")
    notification_status_details: Optional[str] = Field(
        None, alias="notificationStatusDetails"
    )
    responding_actor: str = Field(alias="respondingActor")
    responding_actor_id: str = Field(alias="respondingActorId")
    originating_event_id: str = Field(alias="originatingEventId")
    sent_from: str = Field(alias="sentFrom")
    view_info: Optional[ViewInfo] = Field(None, alias="viewInfo")


class LessonNotificationsPage(ResponseModel):
    """
    A model representing a page of Instructor lesson notifications.

    **Fields**:

    * **notifications**: `List[LessonNotificationDetails]` - A list of lesson notifications on this page.
    * **total_notifications**: `int` - Total number of notifications matching the query.
    """

    notifications: List[LessonNotificationDetails] = Field(default_factory=list)
    total_notifications: int = Field(alias="totalNotifications")


class QueryLessonNotificationsRequest(BaseModel):
    actor_id: Optional[str] = None
    lesson_id: Optional[str] = None
    lesson_category: Optional[List[LessonCategory]] = None
    state: Optional[List[ViewState]] = None
    expires_before: Optional[int] = None
    expires_on_or_after: Optional[int] = None
    sent_before: Optional[int] = None
    sent_on_or_after: Optional[int] = None
    order_by: Optional[NotificationSortField] = None
    sort_direction: Optional[str] = None
    page: int = 1
    page_size: int = 100
    model_config = ConfigDict(use_enum_values=True)
