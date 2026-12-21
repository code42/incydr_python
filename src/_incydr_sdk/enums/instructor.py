from _incydr_sdk.enums import _Enum


class LessonCategory(_Enum):
    """
    Enum indicating possible Instructor lesson categories.
    """

    SITUATIONAL = "Situational"
    RESPONSIVE = "Responsive"
    CUSTOM = "Custom"


class LessonMutablePath(_Enum):
    """
    Enum indicating fields on an Instructor lesson that have been customized.
    """

    VIDEO_URL = "VideoUrl"
    THUMBNAIL_URL = "ThumbnailUrl"
    EMAIL_SUBJECT = "EmailSubject"
    EMAIL_MESSAGE = "EmailMessage"
    NAME = "Name"
    DESCRIPTION = "Description"
    CATEGORY = "Category"


class ViewState(_Enum):
    """
    Enum indicating possible view states for an Instructor lesson notification.
    """

    UNWATCHED = "Unwatched"
    WATCHED = "Watched"
    UNTRACKABLE = "Untrackable"
    UNWATCHABLE = "Unwatchable"


class NotificationSortField(_Enum):
    """
    Enum indicating possible fields by which to sort Instructor lesson notifications.
    """

    SENT_TIME = "SentTime"
    ACTOR = "Actor"
    LESSON_TITLE = "LessonTitle"
    WATCHED_TIME = "WatchedTime"
    LESSON_CATEGORY = "LessonCategory"


class OriginatingMethod(_Enum):
    """
    Enum indicating how an Instructor lesson notification was triggered.
    """

    MANUAL = "Manual"
    AUTOMATED_VIA_ALERTING = "AutomatedViaAlerting"
    AUTOMATED_VIA_WATCHLIST_TRIGGER = "AutomatedViaWatchlistTrigger"


class MessagingMethod(_Enum):
    """
    Enum indicating the channel used to deliver an Instructor lesson notification.
    """

    EMAIL = "Email"
    SLACK = "Slack"
    TEAMS = "Teams"
    THIRD_PARTY_INTEGRATION = "ThirdPartyIntegration"


class LessonNotificationStatus(_Enum):
    """
    Enum indicating possible delivery statuses for an Instructor lesson notification.
    """

    MANUAL_RESPONSE = "ManualResponse"
    SKIPPED = "Skipped"
    SENT = "Sent"
    FAILED = "Failed"
