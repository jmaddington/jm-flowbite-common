# jm-flowbite-common

Server-rendered pagination and messages for Django projects using Flowbite. The included stylesheet is scoped to the components. It works on its own and alongside Tailwind CSS 4. No JavaScript, Node build, CDN or database setup is required.

## Install

Install from the Git tag with Python 3.10 or newer and a compatible Django version (5.2 or 6.0).

```sh
python -m pip install "jm-flowbite-common @ git+https://github.com/jmaddington/jm-flowbite-common.git@v0.1.0"
```

Add `"jm_flowbite_common"` to `INSTALLED_APPS`. Enable the Django app template loader (`APP_DIRS=True` in the standard Django backend) and `django.contrib.staticfiles`. Include the stylesheet once inside your page head.

```django
{% load jm_flowbite %}
{% jm_styles %}
```

The tag resolves the CSS through Django's static storage. It adds the package version to unversioned URLs and preserves existing query parameters. Run your normal `collectstatic` step when deploying.

## Keep filters while paging

Pass a Django `Page` to the template. Replace the sample rows with your filtered, ordered queryset.

```python
from django.core.paginator import Paginator
from django.shortcuts import render


def catalog(request):
    rows = ["Basil", "Chives", "Dill", "Mint", "Thyme"]
    page = Paginator(rows, 2).get_page(request.GET.get("page"))
    return render(request, "catalog.html", {"results": page})
```

In `catalog.html`, place the pager below the list.

```django
{% load jm_flowbite %}
<ul id="results">
  {% for item in results %}<li>{{ item }}</li>{% endfor %}
</ul>
{% jm_pagination results label="Catalog pages" anchor="results" %}
```

A request for `?color=red&color=green&page=2` keeps both colors on the next page. Links are relative to the current path. The pager disappears if all results fit on one page. Narrow containers get a compact layout.

| Option | Default | Use |
| --- | --- | --- |
| `param` | `"page"` | Set the query key, e.g. `param="notes_page"` for a second list. Read that same key in the view. |
| `anchor` | Empty | Append an encoded fragment. The leading `#` is optional. |
| `label` | `"Pagination"` | Give the navigation landmark a distinct accessible name. |
| `query` | `request.GET` | Supply a Django `QueryDict` to choose which parameters to keep or to render without a request. |

Only put public filter values in pagination links. Use the `query` option to allowlist parameters when a page also receives private values.

## Messages and layout

`{% jm_messages %}` reads the template's `messages` variable, normally provided by Django's messages context processor. It renders text with escaping and uses the numeric Django level for the notification style. Render it once per page.

You can also extend the optional base template. It includes the stylesheet and messages.

```django
{% extends "jm_flowbite_common/base.html" %}
{% load jm_flowbite %}
{% block title %}Catalog{% endblock %}
{% block page_heading %}<h1>Catalog</h1>{% endblock %}
{% block content %}
  {% for item in results %}<p>{{ item }}</p>{% endfor %}
  {% jm_pagination results %}
{% endblock %}
```

The base exposes `title`, `extra_head`, `additional_css`, `body`, `page_heading`, `message`, `content`, `additional_js` and `extra_js`. The heading, message and content blocks are inside `body`.

Set `--jmfc-accent` and `--jmfc-on-accent` on a parent to change the active page colors. Use a parent with class `dark` or `data-theme="dark"` for dark mode. To customize the markup, override `jm_flowbite_common/pagination.html` or `jm_flowbite_common/messages.html` in your project's template directory.

## Run the example and tests

From a checkout in a fresh virtual environment, install the project and run the demo.

```sh
python -m pip install -e .
python example/demo.py
```

Open [the seed library](http://127.0.0.1:8000/), select two groups and follow **Next**. Both selections should persist. The example runs on loopback with synthetic data.

To test the distribution, build in a clean checkout and install the wheel in a fresh virtual environment.

```sh
python -m pip install build
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
```
