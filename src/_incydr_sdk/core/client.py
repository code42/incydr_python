import base64
import json
import logging
from collections import deque

from requests.adapters import HTTPAdapter
from requests_toolbelt import user_agent
from requests_toolbelt.sessions import BaseUrlSession

from _incydr_sdk.__version__ import __version__
from _incydr_sdk.actors.client import ActorsClient
from _incydr_sdk.agents.client import AgentsClient
from _incydr_sdk.alert_rules.client import AlertRulesClient
from _incydr_sdk.alerts.client import AlertsClient
from _incydr_sdk.audit_log.client import AuditLogClient
from _incydr_sdk.cases.client import CasesClient
from _incydr_sdk.core.auth import APIClientAuth
from _incydr_sdk.core.auth import RefreshTokenAuth
from _incydr_sdk.core.settings import IncydrSettings
from _incydr_sdk.core.utils import IncydrRequestRetryStrategy
from _incydr_sdk.customer.client import CustomerClient
from _incydr_sdk.departments.client import DepartmentsClient
from _incydr_sdk.devices.client import DevicesClient
from _incydr_sdk.directory_groups.client import DirectoryGroupsClient
from _incydr_sdk.file_events.client import FileEventsClient
from _incydr_sdk.files.client import FilesClient
from _incydr_sdk.instructor.client import InstructorClient
from _incydr_sdk.legal_hold.client import LegalHoldClient
from _incydr_sdk.orgs.client import OrgsClient
from _incydr_sdk.risk_indicator_categories.client import RiskIndicatorCategories
from _incydr_sdk.risk_profiles.client import RiskProfiles
from _incydr_sdk.sessions.client import SessionsClient
from _incydr_sdk.trusted_activities.client import TrustedActivitiesClient
from _incydr_sdk.users.client import UsersClient
from _incydr_sdk.watchlists.client import WatchlistsClient

_base_user_agent = user_agent("incydrSDK", __version__)


class Client:
    """
    An HTTP client for interacting with the Code42 Incydr API.

    **Parameters**:

    * **url**: `str` The url of your Incydr API gateway. See the [developer getting started guide](https://developer.code42.com/api/#section/User-Guides/Get-started)
        to find your API domain based on your console login URL.
    * **api_client_id**: `str` The ID of your [Incydr API Client](https://code42.com/r/support/api-client-create)
    * **api_client_secret**: `str` The Secret for your Incydr API Client.

    Usage example:

        >>> import incydr
        >>> client = incydr.Client(url="<api_domain>", api_client_id="<client_id>", api_client_secret="<client_secret>")

    """

    def __init__(
        self,
        url: str = None,
        api_client_id: str = None,
        api_client_secret: str = None,
        skip_auth: bool = False,
        **settings_kwargs,
    ):
        self._settings = IncydrSettings(
            url=url,
            api_client_id=api_client_id,
            api_client_secret=api_client_secret,
            **settings_kwargs,
        )
        self._request_history = deque(maxlen=self._settings.max_response_history)

        self._session = BaseUrlSession(base_url=self._settings.url)
        self._session.headers["User-Agent"] = (
            self._settings.user_agent_prefix or ""
        ) + _base_user_agent
        if self._settings.refresh_token and self._settings.refresh_url:
            self._session.auth = RefreshTokenAuth(
                session=self._session,
                refresh_url=self._settings.refresh_url,
                refresh_token=self._settings.refresh_token.get_secret_value(),
            )
        else:
            self._session.auth = APIClientAuth(
                session=self._session,
                api_client_id=self._settings.api_client_id,
                api_client_secret=self._settings.api_client_secret,
            )

        def response_hook(response, *args, **kwargs):
            level = self._settings.log_level
            if level == logging.INFO:
                self.settings._log_response_info(response)
            if level == logging.DEBUG:
                self.settings._log_response_debug(response)

            self._request_history.appendleft(response)
            response.raise_for_status()

        self._session.hooks["response"] = [response_hook]

        if self._settings.retry_on_rate_limit:
            rate_limit_retry_strategy = IncydrRequestRetryStrategy(
                logger=self._settings.logger,
                total=None,
                status=3,  # retry up to 3 times
                connect=False,
                read=False,
                redirect=False,
                other=False,  # We do not want to retry on non-status causes.
                backoff_factor=5,  # if `retry-after` header isn't present, use 5 second exponential backoff
                status_forcelist=[
                    429
                ],  # this only handles 429 errors. Does not retry 5xx.
            )
            rate_limit_retry_adapter = HTTPAdapter(
                max_retries=rate_limit_retry_strategy
            )
            self._session.mount(self._session.base_url, rate_limit_retry_adapter)

        self._actors = ActorsClient(self)
        self._agents = AgentsClient(self)
        self._alerts = AlertsClient(self)
        self._alert_rules = AlertRulesClient(self)
        self._audit_log = AuditLogClient(self)
        self._cases = CasesClient(self)
        self._customer = CustomerClient(self)
        self._departments = DepartmentsClient(self)
        self._devices = DevicesClient(self)
        self._directory_groups = DirectoryGroupsClient(self)
        self._file_events = FileEventsClient(self)
        self._files = FilesClient(self)
        self._instructor = InstructorClient(self)
        self._legal_hold = LegalHoldClient(self)
        self._orgs = OrgsClient(self)
        self._sessions = SessionsClient(self)
        self._trusted_activities = TrustedActivitiesClient(self)
        self._users = UsersClient(self)
        self._risk_profiles = RiskProfiles(self)
        self._risk_indicator_categories = RiskIndicatorCategories(self)
        self._watchlists = WatchlistsClient(self)

        if not skip_auth:
            self._session.auth.refresh()

    @property
    def tenant_id(self):
        """Property returning the current tenant ID."""
        token = self.session.auth.token_response.access_token.get_secret_value()
        payload = token.encode("ascii").split(b".")[-2]
        extra = len(payload) % 4
        if extra > 0:
            payload += b"=" * (4 - extra)
        return json.loads(base64.urlsafe_b64decode(payload))["tenantUid"]

    @property
    def request_history(self):
        """
        Property returning a list of the last `n` number of [`requests.Response`](https://requests.readthedocs.io/en/latest/api/#requests.Response)
        objects received, where `n` equals the `client.settings.max_response_history` value (default=5).

        The most recent request is the first item in the list: `client.request_history[0]`
        """
        return list(self._request_history)

    @property
    def settings(self):
        """
        Property returning an [`IncydrSettings`](../settings) object that contains the configuration for this client.
        """
        return self._settings

    @property
    def session(self):
        """
        Property returning the core [`requests.Session`](https://requests.readthedocs.io/en/latest/api/#request-sessions) used to make all
        HTTP requests.

        Contains a hook that prepends the base url of the Code42 API gateway to each request url.

        Usage:

            >>> response = client.session.get("/v1/users")
            >>> response
            <Response [200]>
            >>> response.url
            'https://api.us.code42.com/v1/users'
        """
        return self._session

    @property
    def actors(self):
        """
        Property returning an [`ActorsClient`](../actors) for interacting with `/v*/actors` API endpoints.

        Usage:
            >>> clients.actors.v1.get_page()
        """
        return self._actors

    @property
    def agents(self):
        """
        Property returning an [`AgentsClient`](../agents) for interacting with
        `/v*/agents` API endpoints.
        Usage:
            >>> client.agents.v1.get_page()
        """
        return self._agents

    @property
    def alerts(self):
        """
        (DEPRECATED) Property returning an [`AlertsClient`](../alerts) for interacting with
        `/v*/alerts` API endpoints.
        Usage:
            >>> client.alerts.v1.get_page()
        """
        return self._alerts

    @property
    def alert_rules(self):
        """
        Property returning a [`AlertRules`](../alert_rules) for interacting with `/v*/alert-rules` and `/v*/alerts/rules* API endpoints.

        Usage:

            >>> client.alert_rules.v1.add_users(rule_id='test', users=['user-id-1', 'user-id-2'])

        """
        return self._alert_rules

    @property
    def audit_log(self):
        """
        Property returning an [`AuditLogClient`](../audit_log) for interacting with
        `/v*/audit` API endpoints.
        Usage:
            >>> client.audit_log.v1.get_page()
        """
        return self._audit_log

    @property
    def cases(self):
        """
        Property returning a [`CasesClient`](../cases) for interacting with `/v*/cases` API endpoints.

        Usage:

            >>> client.cases.v1.create(name="Test", description="My Description")

        """
        return self._cases

    @property
    def customer(self):
        """
        Property returning a [`CustomerClient`](../customer) for interacting with `/v*/customer` API endpoints.

        Usage:

            >>> client.customer.v1.get()

        """
        return self._customer

    @property
    def departments(self):
        """
        Property returning a [`DepartmentsClient`](../departments) for interacting with `/v*/departments` API endpoints.
        Usage:

            >>> client.departments.v1.get_page()

        """
        return self._departments

    @property
    def devices(self):
        """
        Property returning a [`DevicesClient`](../devices) for interacting with `/v*/devices` API endpoints.
        Usage:

            >>> client.devices.v1.get_page(active=True)

        """
        return self._devices

    @property
    def directory_groups(self):
        """
        Property returning a [`DirectoryGroupsClient`](../directory_groups) for interacting with `/v*/directory-groups` API endpoints.
        Usage:

            >>> client.directory_groups.v1.get_page()

        """
        return self._directory_groups

    @property
    def file_events(self):
        """
        Property returning a [`FileEventsClient`](../file_events) for interacting with `/v*/file-events` API endpoints.
        Usage:

            >>> from incydr import EventQuery
            >>> query = EventQuery(start_date='P30D').equals('file.category', 'Document')

            >>> client.file_events.v2.search(query)

        """
        return self._file_events

    @property
    def files(self):
        """
        Property returning a [`FilesClient`](../files) for interacting with `/v1/files` API endpoints.
        Usage:

            >>> client.files.v1.get_file_by_sha256("sha256 hash", "/path/to/file.extension")
        """
        return self._files

    @property
    def instructor(self):
        """
        Property returning an [`InstructorClient`](../instructor) for interacting with `/v1/instructor` API endpoints.

        Usage:

            >>> client.instructor.v1.get_lesson("lesson-id")
        """
        return self._instructor

    @property
    def legal_hold(self):
        """
        Property returning a [`LegalHoldClient`](../legal_hold) for interacting with `/v1/legal-hold` API endpoints.

        Usage:

            >>> client.legal_hold.v1.iter_all_matters()
        """
        return self._legal_hold

    @property
    def orgs(self):
        """
        Property returning an ['OrgsClient'](../orgs) for interacting with `/v1/orgs` API endpoints.
        Usage:

            >>> client.orgs.v1.list()
        """
        return self._orgs

    @property
    def sessions(self):
        """
        Property returning a [`SessionsClient`](../sessions) for interacting with `/v*/sessions` API endpoints.
        Usage:

            >>> client.items.v1.get_page(has_alerts=True)

        """
        return self._sessions

    @property
    def trusted_activities(self):
        """
        Property returning a [`TrustedActivitiesClient`](../trusted_activities) for interacting with
        `/v*/trusted-activities` API endpoints.

        Usage:

            >>> client.trusted_activities.v2.get_page()

        """
        return self._trusted_activities

    @property
    def users(self):
        """
        Property returning a [`UsersClient`](../users) for interacting with `/v*/users` API endpoints.
        Usage:

            >>> client.users.v1.get_page(active=True)

        """
        return self._users

    @property
    def risk_profiles(self):
        """
        Property returning a [`RiskProfilesClient`](../risk_profiles) for interacting with
        `/v*/user_risk_profiles` API endpoints.

        Usage:

            >>> client.risk_profiles.v1.get_risk_profile("23")

        """
        return self._risk_profiles

    @property
    def risk_indicator_categories(self):
        """
        Property returning a [`RiskIndicatorCategories`](../risk_indicator_categories) client for interacting
        with `/v*/risk_indicator_categories` API endpoints.

        Usage:
            >>> client.risk_indicator_categories.v1.list_categories(active=True)
        """
        return self._risk_indicator_categories

    @property
    def watchlists(self):
        """
        Property returning a [`WatchlistsClient`](../watchlists) for interacting with `/v*/watchlists` API endpoints.
        Usage:

            >>> client.watchlists.v1.get_page()
        """
        return self._watchlists
