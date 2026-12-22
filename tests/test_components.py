"""Exercise the public tags as a small installed Django project."""

import secrets
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import django
from django.conf import settings
from django.contrib.messages import constants
from django.contrib.messages.storage.base import Message
from django.core.management import call_command
from django.core.paginator import Paginator
from django.http import QueryDict
from django.template import TemplateSyntaxError, engines
from django.test import RequestFactory, override_settings

from jm_flowbite_common import __version__

settings.configure(
    SECRET_KEY=secrets.token_urlsafe(),
    INSTALLED_APPS=["django.contrib.staticfiles", "jm_flowbite_common"],
    STATIC_URL="/assets/",
    TEMPLATES=[{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True}],
)
django.setup()

factory = RequestFactory()


def render(source, *, request=None, **context):
    template = engines["django"].from_string("{% load jm_flowbite %}" + source)
    return template.render(context, request)


class Links(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.links = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.links.append(dict(attrs))


class PagerTests(unittest.TestCase):
    def setUp(self):
        self.pages = Paginator(range(280), 10)

    def pager(self, number, options="", path="/", **context):
        return render(
            "{% jm_pagination results " + options + " %}",
            results=self.pages.page(number),
            request=factory.get(path),
            **context,
        )

    def test_every_link_preserves_repeated_and_empty_filters(self):
        html = self.pager(3, path="/?topic=red&topic=green&phrase=a%26b+%2B+c&blank=&page=3&page=4")
        links = Links(html).links
        self.assertGreater(len(links), 2)
        for link in links:
            url = urlsplit(link["href"])
            self.assertEqual((url.scheme, url.netloc, url.path), ("", "", ""))
            query = parse_qs(url.query, keep_blank_values=True)
            self.assertEqual(query["topic"], ["red", "green"])
            self.assertEqual(query["phrase"], ["a&b + c"])
            self.assertEqual(query["blank"], [""])
            self.assertEqual(len(query["page"]), 1)
        self.assertNotIn("&topic=", html)
        self.assertIn("&amp;topic=", html)

    def test_second_pager_and_anchor(self):
        html = self.pager(
            7, 'param="more" anchor="#new items" label="More results"', "/?page=9&more=7"
        )
        self.assertIn('aria-label="More results"', html)
        actions = {a.get("rel"): a["href"] for a in Links(html).links}
        self.assertEqual(actions["prev"], "?page=9&more=6#new%20items")
        self.assertEqual(actions["next"], "?page=9&more=8#new%20items")

    def test_query_override_does_not_modify_inputs(self):
        request = factory.get("/?exclude=hidden")
        query = QueryDict("sort=title&page=2", mutable=True)
        html = render(
            "{% jm_pagination page query=filters %}",
            request=request,
            page=self.pages.page(2),
            filters=query,
        )
        self.assertNotIn("exclude", html)
        self.assertIn("?sort=title&amp;page=3", html)
        self.assertEqual(query.urlencode(), "sort=title&page=2")
        self.assertEqual(request.GET.urlencode(), "exclude=hidden")

    def test_explicit_query_without_request(self):
        html = render(
            "{% jm_pagination page query=filters %}", page=self.pages.page(1), filters=QueryDict()
        )
        self.assertIn('href="?page=2"', html)

    def test_long_lists_have_bounded_links_and_one_current_page(self):
        html = self.pager(13)
        self.assertEqual(html.count('aria-current="page"'), 1)
        self.assertLessEqual(len(Links(html).links), 10)
        self.assertIn('href="?page=1"', html)
        self.assertIn('href="?page=28"', html)
        self.assertNotIn('href="?page=13"', html)
        self.assertIn("…", html)

    def test_rendering_controls_does_not_fetch_rows(self):
        class UnloadedRows:
            def __len__(self):
                raise AssertionError("Pager evaluated the rows")

        page = self.pages.page(2)
        page.object_list = UnloadedRows()
        html = render("{% jm_pagination page %}", page=page, request=factory.get("/"))
        self.assertIn('href="?page=3"', html)

    def test_edges_are_disabled(self):
        for number, missing, present in ((1, "prev", "next"), (28, "next", "prev")):
            with self.subTest(number=number):
                html = self.pager(number)
                self.assertNotIn(f'rel="{missing}"', html)
                self.assertIn(f'rel="{present}"', html)
                self.assertIn('aria-disabled="true"', html)

    def test_empty_or_single_page_has_no_navigation(self):
        for n in (0, 1, 10):
            self.assertEqual(
                render("{% jm_pagination p %}", p=Paginator(range(n), 10).page(1)).strip(), ""
            )

    def test_untrusted_input_stays_text(self):
        html = self.pager(
            2,
            "anchor=fragment label=heading",
            "/?term=%22%3E%3Cimg%3E",
            fragment='x"><img>',
            heading='"><script>bad()</script>',
        )
        self.assertNotIn("<script", html)
        self.assertNotIn("<img", html)
        self.assertIn("#x%22%3E%3Cimg%3E", html)

    def test_missing_request_or_typo_is_actionable(self):
        with self.assertRaisesRegex(TemplateSyntaxError, "request"):
            render("{% jm_pagination page %}", page=self.pages.page(1))
        with self.assertRaisesRegex(TemplateSyntaxError, "Page"):
            render("{% jm_pagination misspelled %}", request=factory.get("/"))
        with self.assertRaisesRegex(TemplateSyntaxError, "param"):
            self.pager(1, 'param=""')


class IntegrationTests(unittest.TestCase):
    def test_messages_escape_text_and_handle_custom_tags(self):
        html = render(
            "{% jm_messages %}",
            messages=[
                Message(constants.ERROR, "<img>", extra_tags="custom"),
                Message(constants.SUCCESS, "Saved."),
                Message(constants.WARNING, "Try again."),
                Message(27, "Other"),
            ],
        )
        self.assertNotIn("<img>", html)
        self.assertIn("&lt;img&gt;", html)
        self.assertEqual(html.count('role="alert"'), 2)
        self.assertEqual(html.count('role="status"'), 2)
        self.assertIn("Saved.", html)
        self.assertIn("Other", html)
        self.assertNotIn("custom", html)
        self.assertFalse(render("{% jm_messages %}").strip())

    def test_shared_layout_renders_blocks_once_in_order(self):
        blocks = [
            "extra_head",
            "additional_css",
            "page_heading",
            "content",
            "additional_js",
            "extra_js",
        ]
        source = '{% extends "jm_flowbite_common/base.html" %}' + "".join(
            "{% block " + name + " %}[" + name + "]{% endblock %}" for name in blocks
        )
        html = engines["django"].from_string(source).render({})
        self.assertEqual(html.count("components.css"), 1)
        for name in blocks:
            self.assertEqual(html.count(f"[{name}]"), 1)
        offsets = [html.index(f"[{name}]") for name in blocks]
        self.assertEqual(offsets, sorted(offsets))

    def test_collectstatic_serves_the_packaged_stylesheet(self):
        with tempfile.TemporaryDirectory() as root, override_settings(STATIC_ROOT=root):
            call_command("collectstatic", interactive=False, verbosity=0)
            asset = Path(root, "jm_flowbite_common", "components.css")
            self.assertIn(".jmfc-pager", asset.read_text(encoding="utf-8"))
            html = render("{% jm_styles %}")
            self.assertIn(f"/assets/jm_flowbite_common/components.css?v={__version__}", html)

    def test_existing_asset_query_is_preserved(self):
        with override_settings(STORAGES={"staticfiles": {"BACKEND": __name__ + ".CustomStorage"}}):
            html = render("{% jm_styles %}")
            self.assertIn('href="/custom/components.css?revision=7&amp;variant=2"', html)


class CustomStorage:
    def url(self, name):
        return "/custom/components.css?revision=7&variant=2"
