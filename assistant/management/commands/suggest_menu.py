"""`manage.py suggest_menu <slug>`: stream an AI menu suggestion to the terminal.

Read-only: it prints a suggestion for the editor and never changes the menu.
"""

from django.core.management.base import BaseCommand, CommandError

from assistant.application.suggest_menu import stream_menu_suggestion
from assistant.domain.errors import LLMError, SuggestionRejected
from assistant.domain.models import MenuSuggestion
from assistant.infrastructure.llm.factory import build_suggester
from assistant.infrastructure.menus import current_menu_page_ids
from assistant.infrastructure.pages import load_page_nodes


class Command(BaseCommand):
    help = "Stream an AI suggestion for a menu (read-only)."

    def add_arguments(self, parser):
        parser.add_argument("slug", help='Menu slug, e.g. "main".')

    def handle(self, *args, slug, **options):
        suggester = build_suggester()
        self.stdout.write(
            f'Asking {suggester.client.settings.model} for menu "{slug}"...', self.style.HTTP_INFO
        )
        self.stdout.flush()
        try:
            for event in stream_menu_suggestion(
                slug, load_page_nodes(), suggester, current_menu_page_ids(slug)
            ):
                self._show(event)
        except (LLMError, SuggestionRejected) as exc:
            raise CommandError(f"[{exc.code}] {exc}") from None

    def _show(self, event):
        out = self.stdout
        if event.kind == "tool_start":
            out.write(f"\n-> tool {event.data['name']}({event.data['arguments']})")
        elif event.kind == "tool_result":
            status = "ok" if event.data["ok"] else "error"
            out.write(f"<- {event.data['name']}: {status}, {event.data['chars']} chars")
        elif event.kind == "delta":
            out.write(event.data["text"], ending="")
        elif event.kind == "retry":
            out.write(
                f"\n!! rejected (attempt {event.data['attempt']}): {event.data['error']}",
                self.style.WARNING,
            )
        elif event.kind == "done":
            out.write("")
            self._summary(event.suggestion, event.data)
        out.flush()  # keep events in order with the log lines on stderr

    def _summary(self, suggestion: MenuSuggestion, data: dict):
        out = self.stdout
        out.write(
            f"\nDone: {data.get('llm_calls')} LLM calls, {data.get('tool_rounds')} tool rounds, "
            f"confidence {suggestion.confidence:.2f}",
            self.style.SUCCESS,
        )
        for item in suggestion.items:
            out.write(f"  [{item.action}] {item.title} (page {item.page_id})")
            for child in item.children:
                out.write(f"      - [{child.action}] {child.title} (page {child.page_id})")
        out.write(f"Reasoning: {suggestion.reasoning}")
