# Codebase Signatures & Symbol Index

Quick-reference catalog of function and method signatures, arguments, and return types.

## [`assistant/application/suggest_menu.py`](../assistant/application/suggest_menu.py)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `stream_menu_suggestion` | `stream_menu_suggestion(menu_slug: str, pages: Sequence[PageNode], suggester: MenuSuggesterPort, current_page_ids: frozenset[int]) -> Iterator[SuggestionEvent]` | L11 | 4 |
| `suggest_menu` | `suggest_menu(menu_slug: str, pages: Sequence[PageNode], suggester: MenuSuggesterPort, current_page_ids: frozenset[int]) -> MenuSuggestion` | L37 | 6 |

## [`assistant/apps.py`](../assistant/apps.py)

### Classes
- **`class AssistantConfig`** (L4)

## [`assistant/domain/errors.py`](../assistant/domain/errors.py)

### Classes
- **`class SuggestionRejected`** (L4)
  *A suggestion broke a guardrail. `code` is stable and machine-readable.*
- **`class LLMError`** (L12)
  *Base for failures of the AI model behind a port. `code` is stable.*
- **`class LLMUnavailableError`** (L20)
  *Transient failure (timeouts, 429, 5xx, network) that persisted after the retries.*
- **`class LLMRequestError`** (L24)
  *The provider refused the request (400/401/403/...); retrying cannot help.*
- **`class LLMContractError`** (L28)
  *The model answered, but not with a valid result: refusal, truncation, invalid output*

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `SuggestionRejected.__init__` | `__init__(self, code: str, message: str)` | L7 | 2 |
| `LLMError.__init__` | `__init__(self, code: str, message: str)` | L15 | 2 |

## [`assistant/domain/guards.py`](../assistant/domain/guards.py)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `_check_item` | `_check_item(item: SuggestedItem, pages: dict[int, PageNode], seen: set[int], current: frozenset[int]) -> SuggestedItem` | L29 | 1 |
| `_check_count` | `_check_count(items: Iterable[SuggestedItem], limit: int) -> None` | L61 | 1 |
| `validate_suggestion` | `validate_suggestion(suggestion: MenuSuggestion, pages: Iterable[PageNode], current_page_ids: frozenset[int]) -> MenuSuggestion` | L66 | 2 |

### Types & Interfaces
- `type_alias MAX_TOP_LEVEL_ITEMS` (L22)
- `type_alias MAX_CHILDREN_PER_ITEM` (L23)
- `type_alias MAX_TITLE_LENGTH` (L24)
- `type_alias MAX_REASONING_LENGTH` (L25)

## [`assistant/domain/models.py`](../assistant/domain/models.py)

### Classes
- **`class PageNode`** (L16)
  *A page the assistant may know about (a snapshot of the Wagtail tree).*
- **`class SuggestionRequest`** (L27)
  *What the assistant is asked: propose items for menu `menu_slug` from `pages`.*
- **`class SuggestedItem`** (L39)
  *One proposed menu entry.*
- **`class MenuSuggestion`** (L54)
- **`class SuggestionEvent`** (L61)
  *A streamed progress event; the final `done` event carries the suggestion.*

## [`assistant/domain/ports.py`](../assistant/domain/ports.py)

### Classes
- **`class MenuSuggesterPort`** (L13)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `MenuSuggesterPort.stream` | `stream(self, request: SuggestionRequest) -> Iterator[SuggestionEvent]` | L14 | 1 |

## [`assistant/infrastructure/fake.py`](../assistant/infrastructure/fake.py)

### Classes
- **`class FakeMenuSuggester`** (L8)
  *Implements `MenuSuggesterPort`; records every request it receives.*

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `FakeMenuSuggester.__init__` | `__init__(self, response: MenuSuggestion, events: tuple[SuggestionEvent, ...])` | L11 | 3 |
| `FakeMenuSuggester.stream` | `stream(self, request: SuggestionRequest) -> Iterator[SuggestionEvent]` | L16 | 1 |

## [`assistant/infrastructure/llm/client.py`](../assistant/infrastructure/llm/client.py)

### Classes
- **`class ToolCall`** (L34)
- **`class ChatResult`** (L41)
- **`class ChatClient`** (L63)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `_is_transient` | `_is_transient(status: int) -> bool` | L52 | 1 |
| `_retry_delay` | `_retry_delay(attempt: int, retry_after: str \| None) -> float` | L56 | 1 |
| `ChatClient.__init__` | `__init__(self, settings: LLMSettings)` | L64 | 3 |
| `ChatClient.stream_chat` | `stream_chat(self, messages: list[dict[str, Any]]) -> Iterator[str \| ChatResult]` | L86 | 2 |
| `ChatClient._open` | `_open(self, body: dict[str, Any]) -> httpx.Response` | L133 | 1 |
| `ChatClient._backoff` | `_backoff(self, attempt: int, retry_after: str \| None, reason: str) -> None` | L161 | 1 |
| `ChatClient._error_detail` | `_error_detail(response: httpx.Response) -> str` | L167 | 1 |
| `ChatClient._read_stream` | `_read_stream(response: httpx.Response, result: ChatResult) -> Iterator[str]` | L182 | 1 |

### Types & Interfaces
- `type_alias CONNECT_TIMEOUT_SECONDS` (L27)
- `type_alias BACKOFF_BASE_SECONDS` (L28)
- `type_alias BACKOFF_MAX_SECONDS` (L29)
- `type_alias ERROR_DETAIL_CHARS` (L30)

## [`assistant/infrastructure/llm/factory.py`](../assistant/infrastructure/llm/factory.py)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `build_suggester` | `build_suggester(settings: LLMSettings \| None) -> OpenAICompatSuggester` | L9 | 1 |

## [`assistant/infrastructure/llm/schemas.py`](../assistant/infrastructure/llm/schemas.py)

### Classes
- **`class _Strict`** (L39)
- **`class ChildOut`** (L43)
- **`class ItemOut`** (L49)
- **`class MenuSuggestionOut`** (L56)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `strict_json_schema` | `strict_json_schema(model: type[BaseModel]) -> dict[str, Any]` | L82 | 1 |
| `response_format` | `response_format() -> dict[str, Any]` | L104 | 1 |
| `MenuSuggestionOut.to_domain` | `to_domain(self) -> MenuSuggestion` | L63 | 1 |

### Types & Interfaces
- `type_alias SCHEMA_NAME` (L23)
- `type_alias _UNSUPPORTED_IN_STRICT` (L24)

## [`assistant/infrastructure/llm/settings.py`](../assistant/infrastructure/llm/settings.py)

### Classes
- **`class LLMSettings`** (L11)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `LLMSettings._no_whitespace` | `_no_whitespace(cls, value: SecretStr \| None) -> SecretStr \| None` | L26 | 0 |

## [`assistant/infrastructure/llm/suggester.py`](../assistant/infrastructure/llm/suggester.py)

### Classes
- **`class OpenAICompatSuggester`** (L45)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `_describe` | `_describe(exc: ValidationError \| SuggestionRejected) -> str` | L156 | 1 |
| `OpenAICompatSuggester.__init__` | `__init__(self, client: ChatClient, tools: ToolRegistry)` | L46 | 3 |
| `OpenAICompatSuggester.stream` | `stream(self, request: SuggestionRequest) -> Iterator[SuggestionEvent]` | L59 | 1 |
| `OpenAICompatSuggester._run_tools` | `_run_tools(self, result: ChatResult, messages: list[dict[str, Any]])` | L132 | 1 |

### Types & Interfaces
- `type_alias MAX_VALIDATION_RETRIES` (L28)
- `type_alias FEEDBACK_ERRORS` (L29)
- `type_alias SYSTEM_PROMPT` (L31)

## [`assistant/infrastructure/llm/tools.py`](../assistant/infrastructure/llm/tools.py)

### Classes
- **`class ToolError`** (L32)
  *An expected failure the model may recover from (e.g. "page not found").*
- **`class Tool`** (L37)
- **`class ToolOutcome`** (L53)
- **`class ToolRegistry`** (L58)
- **`class ListPagesArgs`** (L110)
- **`class GetMenuArgs`** (L120)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `_list_pages` | `_list_pages(args: ListPagesArgs) -> dict[str, Any]` | L125 | 0 |
| `_get_menu` | `_get_menu(args: GetMenuArgs) -> dict[str, Any]` | L136 | 0 |
| `default_registry` | `default_registry() -> ToolRegistry` | L143 | 3 |
| `Tool.spec` | `spec(self) -> dict[str, Any]` | L43 | 1 |
| `ToolRegistry.__init__` | `__init__(self, tools: list[Tool], max_output_chars: int)` | L59 | 3 |
| `ToolRegistry.names` | `names(self) -> list[str]` | L64 | 0 |
| `ToolRegistry.specs` | `specs(self) -> list[dict[str, Any]]` | L67 | 2 |
| `ToolRegistry.execute` | `execute(self, name: str, raw_arguments: str) -> ToolOutcome` | L70 | 2 |
| `ToolRegistry._error` | `_error(self, code: str, message: str) -> ToolOutcome` | L94 | 1 |
| `ToolRegistry._truncate` | `_truncate(self, text: str) -> str` | L100 | 2 |

### Types & Interfaces
- `type_alias MAX_OUTPUT_CHARS` (L27)
- `type_alias MAX_PAGES_PER_CALL` (L28)
- `type_alias TOOL_NAME_ECHO_CHARS` (L29)

## [`assistant/infrastructure/menus.py`](../assistant/infrastructure/menus.py)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `load_menu_tree` | `load_menu_tree(slug: str) -> list[dict] \| None` | L6 | 2 |
| `current_menu_page_ids` | `current_menu_page_ids(slug: str) -> frozenset[int]` | L30 | 2 |

## [`assistant/infrastructure/pages.py`](../assistant/infrastructure/pages.py)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `load_page_nodes` | `load_page_nodes() -> list[PageNode]` | L8 | 3 |
| `list_menu_pages` | `list_menu_pages(parent_id: int \| None) -> list[dict] \| None` | L25 | 1 |

## [`assistant/management/commands/suggest_menu.py`](../assistant/management/commands/suggest_menu.py)

### Classes
- **`class Command`** (L16)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `Command.add_arguments` | `add_arguments(self, parser)` | L19 | 0 |
| `Command.handle` | `handle(self)` | L22 | 0 |
| `Command._show` | `_show(self, event)` | L35 | 1 |
| `Command._summary` | `_summary(self, suggestion: MenuSuggestion, data: dict)` | L54 | 1 |

## [`config/settings/base.py`](../config/settings/base.py)

### Types & Interfaces
- `type_alias BASE_DIR` (L11)
- `type_alias SECRET_KEY` (L22)
- `type_alias DEBUG` (L23)
- `type_alias ALLOWED_HOSTS` (L24)
- `type_alias CSRF_TRUSTED_ORIGINS` (L25)
- `type_alias INSTALLED_APPS` (L27)
- `type_alias MIDDLEWARE` (L57)
- `type_alias ROOT_URLCONF` (L68)
- `type_alias TEMPLATES` (L70)
- `type_alias WSGI_APPLICATION` (L86)
- `type_alias DATABASES` (L89)
- `type_alias DEFAULT_AUTO_FIELD` (L93)
- `type_alias AUTH_PASSWORD_VALIDATORS` (L95)
- `type_alias LANGUAGE_CODE` (L102)
- `type_alias TIME_ZONE` (L103)
- `type_alias USE_I18N` (L104)
- `type_alias USE_TZ` (L105)
- `type_alias STATICFILES_FINDERS` (L108)
- `type_alias STATICFILES_DIRS` (L112)
- `type_alias STATIC_ROOT` (L113)
- `type_alias STATIC_URL` (L114)
- `type_alias MEDIA_ROOT` (L115)
- `type_alias MEDIA_URL` (L116)
- `type_alias STORAGES` (L118)
- `type_alias DATA_UPLOAD_MAX_NUMBER_FIELDS` (L124)
- `type_alias EMAIL_BACKEND` (L129)
- `type_alias EMAIL_HOST` (L130)
- `type_alias EMAIL_PORT` (L131)
- `type_alias EMAIL_HOST_USER` (L132)
- `type_alias EMAIL_HOST_PASSWORD` (L133)
- `type_alias EMAIL_USE_TLS` (L134)
- `type_alias EMAIL_USE_SSL` (L135)
- `type_alias DEFAULT_FROM_EMAIL` (L136)
- `type_alias SERVER_EMAIL` (L137)
- `type_alias WAGTAIL_SITE_NAME` (L140)
- `type_alias WAGTAILADMIN_BASE_URL` (L141)
- `type_alias WAGTAILSEARCH_BACKENDS` (L142)
- `type_alias WAGTAILDOCS_EXTENSIONS` (L145)
- `type_alias WAGTAILDOCS_MAX_UPLOAD_SIZE` (L146)
- `type_alias LOGGING` (L148)

## [`config/settings/dev.py`](../config/settings/dev.py)

### Types & Interfaces
- `type_alias DEBUG` (L6)
- `type_alias ALLOWED_HOSTS` (L7)

## [`config/settings/prod.py`](../config/settings/prod.py)

### Types & Interfaces
- `type_alias DEBUG` (L6)
- `type_alias MIDDLEWARE` (L9)
- `type_alias STORAGES` (L16)
- `type_alias SECURE_PROXY_SSL_HEADER` (L22)
- `type_alias SECURE_SSL_REDIRECT` (L23)
- `type_alias SECURE_HSTS_SECONDS` (L24)
- `type_alias SECURE_HSTS_INCLUDE_SUBDOMAINS` (L25)
- `type_alias SECURE_HSTS_PRELOAD` (L26)
- `type_alias SECURE_CONTENT_TYPE_NOSNIFF` (L27)
- `type_alias SECURE_REFERRER_POLICY` (L28)
- `type_alias SESSION_COOKIE_SECURE` (L29)
- `type_alias CSRF_COOKIE_SECURE` (L30)
- `type_alias X_FRAME_OPTIONS` (L31)

## [`core/apps.py`](../core/apps.py)

### Classes
- **`class CoreConfig`** (L4)

## [`core/blocks.py`](../core/blocks.py)

### Classes
- **`class HeadingBlock`** (L10)
- **`class ParagraphBlock`** (L22)
- **`class ImageWithCaptionBlock`** (L29)
- **`class QuoteBlock`** (L43)
- **`class CallToActionBlock`** (L52)
  *A button-style link to an internal page OR an external URL (exactly one).*
- **`class RawEmbedBlock`** (L78)
  *Raw HTML embed (iframes, widgets). Editors must be trusted.*
- **`class BaseStreamBlock`** (L87)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `CallToActionBlock.clean` | `clean(self, value)` | L63 | 4 |

## [`home/apps.py`](../home/apps.py)

### Classes
- **`class HomeConfig`** (L4)

## [`home/management/commands/seed_site.py`](../home/management/commands/seed_site.py)

### Classes
- **`class Command`** (L32)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `heading` | `heading(text, size)` | L16 | 1 |
| `paragraph` | `paragraph(html)` | L20 | 1 |
| `quote` | `quote(text, attribution)` | L24 | 1 |
| `cta` | `cta(text, page, url)` | L28 | 1 |
| `Command.add_arguments` | `add_arguments(self, parser)` | L35 | 0 |
| `Command.handle` | `handle(self)` | L43 | 0 |
| `Command._delete_existing` | `_delete_existing(self)` | L63 | 1 |
| `Command._delete_default_welcome_page` | `_delete_default_welcome_page(self, root)` | L71 | 1 |
| `Command._add` | `_add(self, parent, page)` | L77 | 1 |
| `Command._create_pages` | `_create_pages(self, root)` | L82 | 1 |
| `Command._configure_site` | `_configure_site(self, home)` | L169 | 1 |
| `Command._create_menus` | `_create_menus(self)` | L177 | 1 |

## [`home/migrations/0001_initial.py`](../home/migrations/0001_initial.py)

### Classes
- **`class Migration`** (L10)

## [`home/models.py`](../home/models.py)

### Classes
- **`class HomePage`** (L19)
  *Site root. Exactly one may exist, directly under the tree root.*
- **`class StandardPage`** (L85)
  *Generic content page: About, Services, etc.*
- **`class FormField`** (L108)
- **`class ContactPage`** (L112)
  *Contact form; submissions are stored and optionally emailed to `to_address`.*

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `HomePage.hero_cta_href` | `hero_cta_href(self)` | L71 | 0 |
| `HomePage.clean` | `clean(self)` | L76 | 4 |

## [`navigation/apps.py`](../navigation/apps.py)

### Classes
- **`class NavigationConfig`** (L4)

## [`navigation/migrations/0001_initial.py`](../navigation/migrations/0001_initial.py)

### Classes
- **`class Migration`** (L9)

## [`navigation/models.py`](../navigation/models.py)

### Classes
- **`class LinkFields`** (L26)
  *A link to either an internal page or an external URL (exactly one).*
- **`class Menu`** (L95)
- **`class MenuItem`** (L117)
- **`class SubMenuItem`** (L128)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `LinkFields.__str__` | `__str__(self)` | L53 | 0 |
| `LinkFields.clean` | `clean(self)` | L56 | 4 |
| `LinkFields.title` | `title(self)` | L71 | 1 |
| `LinkFields.get_url` | `get_url(self, request)` | L78 | 2 |
| `LinkFields.url` | `url(self)` | L84 | 0 |
| `LinkFields.is_visible` | `is_visible(self)` | L87 | 2 |
| `Menu.__str__` | `__str__(self)` | L113 | 0 |

## [`navigation/services.py`](../navigation/services.py)

### Classes
- **`class NavLink`** (L21)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `_build_link` | `_build_link(item: LinkFields, current_page: Page \| None, request: HttpRequest \| None) -> NavLink` | L43 | 1 |
| `get_menu_links` | `get_menu_links(slug: str) -> list[NavLink]` | L62 | 17 |
| `NavLink.is_active` | `is_active(self) -> bool` | L30 | 0 |
| `NavLink.aria_current` | `aria_current(self) -> str \| None` | L34 | 0 |

## [`navigation/templatetags/navigation_tags.py`](../navigation/templatetags/navigation_tags.py)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `menu` | `menu(context, slug, template)` | L19 | 0 |

### Types & Interfaces
- `type_alias DEFAULT_TEMPLATE` (L15)

## [`navigation/text.py`](../navigation/text.py)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `normalize_link_title` | `normalize_link_title(value: str) -> str` | L9 | 2 |

## [`static/js/nav.js`](../static/js/nav.js)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `setExpanded` | `setExpanded(button, target, expanded)` | L5 | 0 |

## [`tests/assistant/llm/fakes.py`](../tests/assistant/llm/fakes.py)

### Classes
- **`class ScriptedTransport`** (L73)
  *Returns the scripted responses in order (an Exception item is raised instead).*

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `settings` | `settings() -> LLMSettings` | L16 | 4 |
| `_sse` | `_sse(chunks: list[dict]) -> bytes` | L30 | 1 |
| `reply` | `reply(content: str \| None) -> httpx.Response` | L35 | 24 |
| `make_client` | `make_client() -> tuple[ChatClient, ScriptedTransport]` | L95 | 14 |
| `ScriptedTransport.__init__` | `__init__(self)` | L76 | 2 |
| `ScriptedTransport._handle` | `_handle(self, request: httpx.Request) -> httpx.Response` | L81 | 0 |
| `ScriptedTransport.bodies` | `bodies(self) -> list[dict]` | L91 | 0 |

### Types & Interfaces
- `type_alias FAKE_KEY` (L12)
- `type_alias MODEL` (L13)

## [`tests/assistant/llm/test_client.py`](../tests/assistant/llm/test_client.py)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `run` | `run(client)` | L14 | 27 |
| `test_streams_deltas_then_result_with_usage` | `test_streams_deltas_then_result_with_usage()` | L19 | 0 |
| `test_request_carries_model_max_tokens_stream_and_auth` | `test_request_carries_model_max_tokens_stream_and_auth()` | L30 | 0 |
| `test_no_auth_header_without_key` | `test_no_auth_header_without_key()` | L45 | 0 |
| `test_explicit_connect_and_read_timeouts` | `test_explicit_connect_and_read_timeouts()` | L51 | 0 |
| `test_tool_call_arguments_are_assembled_from_chunks` | `test_tool_call_arguments_are_assembled_from_chunks()` | L57 | 0 |
| `test_refusal_is_reported` | `test_refusal_is_reported()` | L66 | 0 |
| `test_transient_failure_is_retried` | `test_transient_failure_is_retried(failure)` | L86 | 0 |
| `test_backoff_is_exponential_and_bounded_by_max_retries` | `test_backoff_is_exponential_and_bounded_by_max_retries()` | L96 | 0 |
| `test_retry_after_header_is_honoured` | `test_retry_after_header_is_honoured()` | L109 | 0 |
| `test_client_errors_fail_fast_without_retry` | `test_client_errors_fail_fast_without_retry(status)` | L119 | 0 |
| `test_400_reports_the_provider_message` | `test_400_reports_the_provider_message()` | L132 | 0 |
| `test_401_does_not_echo_the_provider_body` | `test_401_does_not_echo_the_provider_body()` | L138 | 0 |
| `test_malformed_stream_is_a_typed_error` | `test_malformed_stream_is_a_typed_error()` | L147 | 0 |
| `test_log_has_model_latency_tokens_but_no_key_or_prompt` | `test_log_has_model_latency_tokens_but_no_key_or_prompt(caplog)` | L158 | 0 |

### Types & Interfaces
- `type_alias MESSAGES` (L11)

## [`tests/assistant/llm/test_command.py`](../tests/assistant/llm/test_command.py)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `use_model` | `use_model(monkeypatch)` | L18 | 2 |
| `test_streams_tools_and_prints_the_validated_suggestion` | `test_streams_tools_and_prints_the_validated_suggestion(monkeypatch, seeded)` | L29 | 0 |
| `test_contract_error_becomes_a_command_error` | `test_contract_error_becomes_a_command_error(monkeypatch, seeded)` | L56 | 0 |

## [`tests/assistant/llm/test_suggester.py`](../tests/assistant/llm/test_suggester.py)

### Classes
- **`class SlugArgs`** (L43)
- **`class Recorder`** (L48)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `answer` | `answer()` | L28 | 2 |
| `item` | `item(page_id, title, action, children)` | L32 | 2 |
| `build` | `build()` | L58 | 14 |
| `run` | `run(suggester)` | L69 | 27 |
| `kinds` | `kinds(events)` | L73 | 2 |
| `test_structured_output_is_parsed_into_a_validated_suggestion` | `test_structured_output_is_parsed_into_a_validated_suggestion()` | L85 | 0 |
| `test_json_schema_is_sent_for_constrained_decoding` | `test_json_schema_is_sent_for_constrained_decoding()` | L99 | 0 |
| `test_validation_retry_feeds_the_error_back_and_recovers` | `test_validation_retry_feeds_the_error_back_and_recovers(bad, hint)` | L129 | 0 |
| `test_validation_retries_are_bounded` | `test_validation_retries_are_bounded()` | L145 | 0 |
| `test_refusal_is_a_typed_error_without_retry` | `test_refusal_is_a_typed_error_without_retry()` | L154 | 0 |
| `test_truncated_answer_is_a_typed_error_without_retry` | `test_truncated_answer_is_a_typed_error_without_retry()` | L162 | 0 |
| `test_valid_tool_call_runs_and_its_result_goes_back_to_the_model` | `test_valid_tool_call_runs_and_its_result_goes_back_to_the_model()` | L173 | 0 |
| `test_unknown_tool_is_blocked_with_a_structured_error_and_the_loop_continues` | `test_unknown_tool_is_blocked_with_a_structured_error_and_the_loop_continues()` | L189 | 0 |
| `test_invalid_tool_arguments_are_rejected_before_execution` | `test_invalid_tool_arguments_are_rejected_before_execution(arguments)` | L208 | 0 |
| `test_max_tool_rounds_then_the_model_must_answer` | `test_max_tool_rounds_then_the_model_must_answer()` | L220 | 0 |
| `test_tool_calls_beyond_the_limit_are_a_contract_error` | `test_tool_calls_beyond_the_limit_are_a_contract_error()` | L233 | 0 |
| `test_long_tool_output_is_truncated` | `test_long_tool_output_is_truncated()` | L244 | 0 |
| `test_a_crashing_tool_returns_an_error_instead_of_raising` | `test_a_crashing_tool_returns_an_error_instead_of_raising()` | L258 | 0 |
| `test_events_stream_in_order_before_the_final_result` | `test_events_stream_in_order_before_the_final_result()` | L276 | 0 |
| `Recorder.__init__` | `__init__(self, result)` | L49 | 3 |
| `Recorder.__call__` | `__call__(self, args)` | L53 | 0 |

### Types & Interfaces
- `type_alias PAGES` (L19)
- `type_alias CURRENT` (L25)
- `type_alias VALID` (L36)

## [`tests/assistant/llm/test_tools.py`](../tests/assistant/llm/test_tools.py)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `registry` | `registry()` | L14 | 0 |
| `call` | `call(registry, name, arguments)` | L18 | 6 |
| `test_only_allowlisted_tools_are_offered` | `test_only_allowlisted_tools_are_offered(registry)` | L23 | 0 |
| `test_list_pages_root_and_children` | `test_list_pages_root_and_children(registry, seeded)` | L30 | 0 |
| `test_draft_and_hidden_pages_never_reach_the_model` | `test_draft_and_hidden_pages_never_reach_the_model(registry, seeded)` | L43 | 0 |
| `test_get_menu_returns_current_items` | `test_get_menu_returns_current_items(registry, seeded)` | L56 | 0 |
| `test_unknown_menu_is_a_tool_error` | `test_unknown_menu_is_a_tool_error(registry, seeded)` | L69 | 0 |
| `test_injection_in_menu_slug_is_rejected_before_execution` | `test_injection_in_menu_slug_is_rejected_before_execution(registry, seeded, slug)` | L77 | 0 |
| `test_bad_parent_id_is_rejected_before_execution` | `test_bad_parent_id_is_rejected_before_execution(registry, seeded, parent_id)` | L83 | 0 |
| `test_current_menu_page_ids_cover_both_levels` | `test_current_menu_page_ids_cover_both_levels(seeded)` | L88 | 0 |

## [`tests/assistant/test_guards.py`](../tests/assistant/test_guards.py)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `run` | `run()` | L29 | 27 |
| `rejected` | `rejected()` | L34 | 13 |
| `test_valid_suggestion_passes_and_is_normalized` | `test_valid_suggestion_passes_and_is_normalized()` | L43 | 0 |
| `test_use_case_passes_page_snapshot_to_the_port` | `test_use_case_passes_page_snapshot_to_the_port()` | L54 | 0 |
| `test_external_url_is_rejected_even_with_a_valid_page` | `test_external_url_is_rejected_even_with_a_valid_page(url)` | L73 | 0 |
| `test_external_url_in_a_dropdown_child_is_rejected` | `test_external_url_in_a_dropdown_child_is_rejected()` | L77 | 0 |
| `test_draft_or_hidden_page_is_rejected` | `test_draft_or_hidden_page_is_rejected(page_id, code)` | L86 | 0 |
| `test_unknown_page_is_rejected` | `test_unknown_page_is_rejected()` | L90 | 0 |
| `test_item_without_page_is_rejected` | `test_item_without_page_is_rejected()` | L94 | 0 |
| `test_second_nesting_level_is_rejected` | `test_second_nesting_level_is_rejected()` | L101 | 0 |
| `test_duplicate_page_is_rejected` | `test_duplicate_page_is_rejected()` | L107 | 0 |
| `test_invisible_title_is_rejected` | `test_invisible_title_is_rejected(title)` | L114 | 0 |
| `test_too_long_title_is_rejected` | `test_too_long_title_is_rejected()` | L118 | 0 |
| `test_flood_of_top_level_items_is_rejected` | `test_flood_of_top_level_items_is_rejected()` | L127 | 0 |
| `test_flood_of_children_is_rejected` | `test_flood_of_children_is_rejected()` | L132 | 0 |
| `test_oversized_reasoning_is_rejected` | `test_oversized_reasoning_is_rejected()` | L140 | 0 |
| `run_with_menu` | `run_with_menu()` | L148 | 2 |
| `test_action_must_match_the_current_menu` | `test_action_must_match_the_current_menu(page_id, action)` | L158 | 0 |
| `test_consistent_actions_pass` | `test_consistent_actions_pass()` | L164 | 0 |
| `test_unknown_action_is_rejected` | `test_unknown_action_is_rejected()` | L172 | 0 |
| `test_confidence_out_of_range_is_rejected` | `test_confidence_out_of_range_is_rejected(confidence)` | L177 | 0 |

### Types & Interfaces
- `type_alias PAGES` (L20)

## [`tests/assistant/test_llm_settings.py`](../tests/assistant/test_llm_settings.py)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `clean_env` | `clean_env(monkeypatch)` | L15 | 0 |
| `test_defaults_need_no_key` | `test_defaults_need_no_key()` | L28 | 0 |
| `test_empty_key_from_env_example_means_no_key` | `test_empty_key_from_env_example_means_no_key(monkeypatch)` | L34 | 0 |
| `test_key_from_env_is_masked_in_repr_str_and_logs` | `test_key_from_env_is_masked_in_repr_str_and_logs(monkeypatch, caplog)` | L39 | 0 |
| `test_invalid_key_error_does_not_contain_the_key` | `test_invalid_key_error_does_not_contain_the_key(monkeypatch, caplog)` | L53 | 0 |
| `test_error_on_another_field_does_not_echo_the_key` | `test_error_on_another_field_does_not_echo_the_key(monkeypatch)` | L69 | 0 |
| `test_masking_is_what_protects_the_key` | `test_masking_is_what_protects_the_key(monkeypatch)` | L80 | 0 |

### Types & Interfaces
- `type_alias FAKE_KEY` (L11)

## [`tests/assistant/test_pages_adapter.py`](../tests/assistant/test_pages_adapter.py)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `test_nodes_mirror_the_seeded_tree` | `test_nodes_mirror_the_seeded_tree(seeded)` | L14 | 0 |
| `test_unpublished_page_from_the_db_is_rejected` | `test_unpublished_page_from_the_db_is_rejected(seeded)` | L23 | 0 |

## [`tests/conftest.py`](../tests/conftest.py)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `root_page` | `root_page(db)` | L7 | 0 |
| `seeded` | `seeded(db)` | L12 | 0 |

## [`tests/contracts/test_navigation_properties.py`](../tests/contracts/test_navigation_properties.py)

### Classes
- **`class TestLinkValidationProperty`** (L47)
- **`class TestVisibilityProperty`** (L84)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `has_visible_char` | `has_visible_char(text: str) -> bool` | L31 | 1 |
| `link_kwargs` | `link_kwargs(target, pages, n)` | L78 | 1 |
| `TestLinkValidationProperty.test_valid_iff_one_target_and_visible_title` | `test_valid_iff_one_target_and_visible_title(self, seeded, has_page, link_url, link_title)` | L50 | 0 |
| `TestVisibilityProperty.test_service_matches_reference_model` | `test_service_matches_reference_model(self, seeded, spec, flags)` | L87 | 0 |

### Types & Interfaces
- `type_alias PBT_SETTINGS` (L21)
- `type_alias PAGE_SLUGS` (L27)
- `type_alias EXTERNAL` (L28)

## [`tests/contracts/test_navigation_regressions.py`](../tests/contracts/test_navigation_regressions.py)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `menu` | `menu(seeded)` | L22 | 0 |
| `test_external_link_with_invisible_title_is_rejected` | `test_external_link_with_invisible_title_is_rejected(menu, link_title)` | L27 | 0 |
| `test_page_link_with_invisible_title_falls_back_to_page_title` | `test_page_link_with_invisible_title_falls_back_to_page_title(menu, seeded, link_title)` | L35 | 0 |
| `test_visible_title_is_kept_but_trimmed` | `test_visible_title_is_kept_but_trimmed(menu)` | L42 | 0 |

### Types & Interfaces
- `type_alias INVISIBLE_TITLES` (L17)
- `type_alias INVISIBLE_IDS` (L18)

## [`tests/contracts/test_navigation_service.py`](../tests/contracts/test_navigation_service.py)

### Classes
- **`class TestNavLinkDto`** (L32)
- **`class TestPositive`** (L52)
- **`class TestEdgeCases`** (L85)
- **`class TestInvalidInput`** (L136)
  *Invalid links are rejected at the model layer before they can reach the service.*
- **`class TestPerformance`** (L161)
- **`class TestTemplateAdapter`** (L183)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `request_` | `request_()` | L24 | 0 |
| `titles` | `titles(links)` | L28 | 5 |
| `TestNavLinkDto.test_fields` | `test_fields(self)` | L33 | 0 |
| `TestNavLinkDto.test_active_properties` | `test_active_properties(self, is_current, is_ancestor, aria_current, is_active)` | L46 | 0 |
| `TestPositive.test_main_menu_structure` | `test_main_menu_structure(self, seeded, request_)` | L53 | 0 |
| `TestPositive.test_external_link` | `test_external_link(self, seeded, request_)` | L65 | 0 |
| `TestPositive.test_current_page` | `test_current_page(self, seeded, request_)` | L71 | 0 |
| `TestPositive.test_parent_of_current_page_is_ancestor` | `test_parent_of_current_page_is_ancestor(self, seeded, request_)` | L77 | 0 |
| `TestEdgeCases.test_unknown_slug_returns_empty_list` | `test_unknown_slug_returns_empty_list(self, seeded, slug)` | L87 | 0 |
| `TestEdgeCases.test_empty_menu_returns_empty_list` | `test_empty_menu_returns_empty_list(self, db)` | L90 | 0 |
| `TestEdgeCases.test_no_current_page_means_nothing_active` | `test_no_current_page_means_nothing_active(self, seeded, request_)` | L94 | 0 |
| `TestEdgeCases.test_site_root_active_only_on_exact_match` | `test_site_root_active_only_on_exact_match(self, seeded, request_)` | L100 | 0 |
| `TestEdgeCases.test_one_nesting_level` | `test_one_nesting_level(self, seeded, request_)` | L106 | 0 |
| `TestEdgeCases.test_page_not_in_menus_is_hidden` | `test_page_not_in_menus_is_hidden(self, seeded, request_)` | L112 | 0 |
| `TestEdgeCases.test_unpublished_page_is_hidden` | `test_unpublished_page_is_hidden(self, seeded, request_)` | L118 | 0 |
| `TestEdgeCases.test_hidden_parent_hides_its_children` | `test_hidden_parent_hides_its_children(self, seeded, request_)` | L122 | 0 |
| `TestEdgeCases.test_hidden_child_is_dropped_parent_stays` | `test_hidden_child_is_dropped_parent_stays(self, seeded, request_)` | L130 | 0 |
| `TestInvalidInput.test_link_validation` | `test_link_validation(self, seeded, fields, error_keys)` | L151 | 0 |
| `TestPerformance.test_query_count_does_not_grow_with_items` | `test_query_count_does_not_grow_with_items(self, seeded, request_)` | L162 | 0 |
| `TestTemplateAdapter.test_tag_renders_service_output` | `test_tag_renders_service_output(self, seeded, request_)` | L184 | 0 |

## [`tests/test_contact_form.py`](../tests/test_contact_form.py)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `test_contact_form_renders_fields` | `test_contact_form_renders_fields(client, seeded)` | L8 | 0 |
| `test_valid_submission_stores_and_emails` | `test_valid_submission_stores_and_emails(client, seeded)` | L14 | 0 |
| `test_invalid_submission_shows_errors` | `test_invalid_submission_shows_errors(client, seeded)` | L30 | 0 |

## [`tests/test_menu_validation.py`](../tests/test_menu_validation.py)

### Classes
- **`class TestMenuItemValidation`** (L16)
- **`class TestCallToActionBlock`** (L59)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `menu` | `menu(db)` | L12 | 0 |
| `TestMenuItemValidation.test_page_and_url_both_set_is_invalid` | `test_page_and_url_both_set_is_invalid(self, menu, seeded)` | L17 | 0 |
| `TestMenuItemValidation.test_neither_page_nor_url_is_invalid` | `test_neither_page_nor_url_is_invalid(self, menu)` | L26 | 0 |
| `TestMenuItemValidation.test_external_url_requires_title` | `test_external_url_requires_title(self, menu)` | L31 | 0 |
| `TestMenuItemValidation.test_page_only_is_valid_and_title_falls_back` | `test_page_only_is_valid_and_title_falls_back(self, menu, seeded)` | L37 | 0 |
| `TestMenuItemValidation.test_explicit_title_wins` | `test_explicit_title_wins(self, menu, seeded)` | L43 | 0 |
| `TestMenuItemValidation.test_url_only_is_valid` | `test_url_only_is_valid(self, menu)` | L47 | 0 |
| `TestMenuItemValidation.test_sub_item_uses_same_validation` | `test_sub_item_uses_same_validation(self, menu, seeded)` | L52 | 0 |
| `TestCallToActionBlock.test_requires_exactly_one_target` | `test_requires_exactly_one_target(self, seeded)` | L60 | 0 |

## [`tests/test_navigation.py`](../tests/test_navigation.py)

### Classes
- **`class TestMenuRendering`** (L24)
- **`class TestActiveState`** (L52)
- **`class TestVisibility`** (L84)
- **`class TestAdmin`** (L98)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `main_nav` | `main_nav(html)` | L13 | 8 |
| `link` | `link(html, href)` | L17 | 5 |
| `TestMenuRendering.test_main_menu_items_and_dropdown` | `test_main_menu_items_and_dropdown(self, client, seeded)` | L25 | 0 |
| `TestMenuRendering.test_footer_menu` | `test_footer_menu(self, client, seeded)` | L34 | 0 |
| `TestMenuRendering.test_nav_landmarks` | `test_nav_landmarks(self, client, seeded)` | L40 | 0 |
| `TestMenuRendering.test_missing_menu_renders_nothing` | `test_missing_menu_renders_nothing(self, seeded)` | L45 | 0 |
| `TestActiveState.test_current_page_marked` | `test_current_page_marked(self, client, seeded)` | L53 | 0 |
| `TestActiveState.test_home_not_active_on_subpages` | `test_home_not_active_on_subpages(self, client, seeded)` | L58 | 0 |
| `TestActiveState.test_home_active_on_home` | `test_home_active_on_home(self, client, seeded)` | L62 | 0 |
| `TestActiveState.test_ancestor_highlighted_for_child_page` | `test_ancestor_highlighted_for_child_page(self, client, seeded)` | L67 | 0 |
| `TestActiveState.test_page_below_menu_item_highlights_ancestor` | `test_page_below_menu_item_highlights_ancestor(self, client, seeded)` | L74 | 0 |
| `TestVisibility.test_show_in_menus_false_hides_item` | `test_show_in_menus_false_hides_item(self, client, seeded)` | L85 | 0 |
| `TestVisibility.test_unpublished_page_hidden` | `test_unpublished_page_hidden(self, client, seeded)` | L92 | 0 |
| `TestAdmin.test_menu_snippet_edit_view_with_nested_inline` | `test_menu_snippet_edit_view_with_nested_inline(self, client, seeded)` | L99 | 0 |

## [`tests/test_pages.py`](../tests/test_pages.py)

### Classes
- **`class TestParentChildRules`** (L12)
- **`class TestHomePageValidation`** (L49)
- **`class TestSeedAndRendering`** (L64)

### Functions & Methods
| Symbol | Signature | Line | Callers |
| :--- | :--- | :--- | :--- |
| `TestParentChildRules.test_home_page_only_at_root` | `test_home_page_only_at_root(self, seeded, root_page)` | L13 | 0 |
| `TestParentChildRules.test_home_page_max_count` | `test_home_page_max_count(self, seeded, root_page)` | L18 | 0 |
| `TestParentChildRules.test_home_page_can_be_created_on_empty_root` | `test_home_page_can_be_created_on_empty_root(self, root_page)` | L22 | 0 |
| `TestParentChildRules.test_standard_page_under_home_and_standard` | `test_standard_page_under_home_and_standard(self, seeded, root_page)` | L30 | 0 |
| `TestParentChildRules.test_contact_page_rules` | `test_contact_page_rules(self, seeded)` | L36 | 0 |
| `TestParentChildRules.test_contact_page_not_under_standard_page` | `test_contact_page_not_under_standard_page(self, seeded)` | L43 | 0 |
| `TestHomePageValidation.test_cta_page_and_url_conflict` | `test_cta_page_and_url_conflict(self, seeded)` | L50 | 0 |
| `TestHomePageValidation.test_cta_text_without_link` | `test_cta_text_without_link(self, seeded)` | L56 | 0 |
| `TestSeedAndRendering.test_seed_creates_tree` | `test_seed_creates_tree(self, seeded)` | L65 | 0 |
| `TestSeedAndRendering.test_seed_is_idempotent` | `test_seed_is_idempotent(self, seeded)` | L71 | 0 |
| `TestSeedAndRendering.test_seed_force_recreates` | `test_seed_force_recreates(self, seeded)` | L77 | 0 |
| `TestSeedAndRendering.test_pages_render` | `test_pages_render(self, client, seeded, path)` | L85 | 0 |
| `TestSeedAndRendering.test_seo_fields_rendered` | `test_seo_fields_rendered(self, client, seeded)` | L90 | 0 |
| `TestSeedAndRendering.test_stream_blocks_rendered` | `test_stream_blocks_rendered(self, client, seeded)` | L95 | 0 |
