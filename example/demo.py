"""A database-free catalog. Run with an installed copy of jm-flowbite-common."""

import secrets
from pathlib import Path

import django
from django.conf import settings
from django.contrib.messages import constants
from django.contrib.messages.storage.base import Message
from django.core.management import execute_from_command_line
from django.core.paginator import Paginator
from django.shortcuts import render
from django.urls import path

settings.configure(
    DEBUG=True,
    SECRET_KEY=secrets.token_urlsafe(),
    ALLOWED_HOSTS=["127.0.0.1", "localhost", "testserver"],
    ROOT_URLCONF=__name__,
    INSTALLED_APPS=["django.contrib.staticfiles", "jm_flowbite_common"],
    STATIC_URL="/static/",
    TEMPLATES=[
        {
            "BACKEND": "django.template.backends.django.DjangoTemplates",
            "DIRS": [Path(__file__).parent / "templates"],
            "APP_DIRS": True,
        }
    ],
)
django.setup()

CATALOG = {
    "Herbs": "Basil Chives Cilantro Dill Fennel Lemonbalm Marjoram Mint Oregano Parsley Sage Thyme",
    "Flowers": "Aster Borage Calendula Cosmos Dahlia Daisy Foxglove Lupine Poppy Rose Viola Zinnia",
    "Vegetables": "Bean Beet Carrot Chard Corn Cucumber Kale Lettuce Pea Pepper Radish Spinach",
}


def catalog(request):
    selected = [name for name in CATALOG if name in request.GET.getlist("group")]
    items = sorted(
        (plant, group) for group in selected or CATALOG for plant in CATALOG[group].split()
    )
    page = Paginator(items, 4).get_page(request.GET.get("page"))
    messages = []
    if selected:
        messages.append(
            Message(constants.INFO, f"Showing {len(items)} varieties in your selection.")
        )
    return render(
        request,
        "catalog.html",
        {"groups": CATALOG.keys(), "selected": selected, "plants": page, "messages": messages},
    )


urlpatterns = [path("", catalog)]

if __name__ == "__main__":
    execute_from_command_line(["demo.py", "runserver", "127.0.0.1:8000", "--noreload"])
