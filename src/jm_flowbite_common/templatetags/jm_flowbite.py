"""Template tags for the optional layout and for existing Django sites."""

from urllib.parse import quote, urlencode, urlsplit

from django import template
from django.contrib.messages import constants
from django.core.paginator import Page
from django.http import QueryDict
from django.templatetags.static import static

from jm_flowbite_common import __version__

register = template.Library()


@register.inclusion_tag("jm_flowbite_common/styles.html")
def jm_styles():
    """Respect an asset host's query parameters, including signed URLs."""
    url = static("jm_flowbite_common/components.css")
    parts = urlsplit(url)
    if not parts.query:
        url = parts._replace(query=urlencode({"v": __version__})).geturl()
    return {"stylesheet": url}


@register.inclusion_tag("jm_flowbite_common/pagination.html", takes_context=True)
def jm_pagination(context, page, *, param="page", anchor="", label="Pagination", query=None):
    """Render an elided page range, changing only the selected query parameter."""
    if not isinstance(page, Page):
        raise template.TemplateSyntaxError("jm_pagination expects a Django Page instance")
    if not isinstance(param, str) or not param.strip():
        raise template.TemplateSyntaxError("jm_pagination needs a nonempty param name")
    if page.paginator.num_pages <= 1:
        return {}

    if query is None:
        request = getattr(context, "request", None) or context.get("request")
        query = getattr(request, "GET", None)
    if not isinstance(query, QueryDict):
        raise template.TemplateSyntaxError(
            "Render jm_pagination with a request or pass a QueryDict using query="
        )

    params = query.copy()
    fragment = str(anchor or "").removeprefix("#")
    suffix = "#" + quote(fragment, safe="") if fragment else ""

    def href(number):
        # QueryDict replaces every old occurrence of param and retains other lists.
        params[param] = str(number)
        return "?" + params.urlencode() + suffix

    numbers = page.paginator.get_elided_page_range(page.number, on_each_side=1, on_ends=1)
    return {
        "page": page,
        "label": label,
        "previous": href(page.previous_page_number()) if page.has_previous() else None,
        "following": href(page.next_page_number()) if page.has_next() else None,
        "entries": [
            (n, href(n) if isinstance(n, int) and n != page.number else None) for n in numbers
        ],
    }


@register.inclusion_tag("jm_flowbite_common/messages.html", takes_context=True)
def jm_messages(context):
    """Read Django messages once. Only standard levels influence the markup."""
    notices = []
    for message in context.get("messages", ()):
        if message.level >= constants.ERROR:
            tone = "error"
        elif message.level >= constants.WARNING:
            tone = "warning"
        elif message.level == constants.SUCCESS:
            tone = "success"
        else:
            tone = "info"
        notices.append((tone, message.level >= constants.WARNING, message))
    return {"notices": notices}
