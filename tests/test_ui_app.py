"""
mirrormanager2 tests for the Flask application.
"""

import os
from datetime import datetime

import pytest

import mirrormanager2.lib
from mirrormanager2.lib import get_host, model


@pytest.fixture(autouse=True)
def setup_all(db_items):
    skip = os.getenv("MM2_SKIP_NETWORK_TESTS", 0)
    if skip:
        raise pytest.skip("Skipping FlaskUiAppTest tests")


def test_index(client):
    """Test the index endpoint."""

    output = client.get("/")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<title>Home - MirrorManager</title>" in data
    assert '<a class="nav-link color-white" href="/mirrors">Mirrors</a>' in data
    assert 'href="/login?next=http://localhost/">Login</a>' in data


def test_index_auth(client, user):
    output = client.get("/")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<title>Home - MirrorManager</title>" in data
    assert '<a class="nav-link color-white" href="/mirrors">Mirrors</a>' in data
    assert 'href="/login?next=http://127.0.0.1:5000/">login/a>' not in data
    assert '<a class="dropdown-item" href="/site/mine">My Sites</a>' in data
    assert 'href="/logout?next=http://localhost/">Log Out</a>' in data


def test_list_mirrors(client):
    """Test the list_mirrors endpoint."""
    output = client.get("/mirrors")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<title>Mirrors - MirrorManager</title>" in data
    assert "<h2>Public active mirrors</h2>" in data
    assert "We currently have 26 active mirrors" in data

    for i in [27, 26, 25]:
        output = client.get(f"/mirrors/Fedora/{i}")
        assert output.status_code == 200
        data = output.get_data(as_text=True)
        assert "<title>Mirrors - MirrorManager</title>" in data
        assert '<a class="nav-link color-white" href="/mirrors">Mirrors</a>' in data
        assert "We currently have 26 active mirrors for Fedora" in data

        output = client.get(f"/mirrors/Fedora Linux/{i}/x86_64")
        assert output.status_code == 200
        data = output.get_data(as_text=True)
        assert "<title>Mirrors - MirrorManager</title>" in data
        assert '<a class="nav-link color-white" href="/mirrors">Mirrors</a>' in data
        assert "We currently have 26 active mirrors on x86_64" in data

        for j in ["US", "FR"]:
            output = client.get(f"/mirrors/Fedora/{i}/x86_64?country={j}")
            assert output.status_code == 200
            data = output.get_data(as_text=True)
            assert "<title>Mirrors - MirrorManager</title>" in data
            assert '<a class="nav-link color-white" href="/mirrors">Mirrors</a>' in data
            assert f"We currently have 1 active mirror for Fedora {i} on x86_64 in {j}" in data

    output = client.get("/mirrors/Fedora/20/i386")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<title>Mirrors - MirrorManager</title>" in data
    assert '<a class="nav-link color-white" href="/mirrors">Mirrors</a>' in data
    # Fedora 20 is not in the DB: the version is not shown
    assert "There are currently no active mirrors registered for Fedora on i386." in data

    output = client.get("/mirrors/Fedora/27/x86_64?country=NL")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<title>Mirrors - MirrorManager</title>" in data
    assert '<a class="nav-link color-white" href="/mirrors">Mirrors</a>' in data
    assert "There are currently no active mirrors registered for Fedora 27 on x86_64 in NL." in data


def test_list_mirrors_pagination(client):
    output = client.get("/mirrors", follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert data.count("mirror-row") == 20
    assert data.count("page-link") == 2
    assert data.count('href="/mirrors?page_size=20&amp;page_number=2') == 1
    assert data.count('<span class="page-link">\n                  1\n') == 1

    output = client.get("/mirrors?page_size=0", follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert data.count("mirror-row") == 26
    assert data.count("page-link") == 0

    output = client.get("/mirrors?page_size=9", follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert data.count("mirror-row") == 9
    assert data.count("page-link") == 3
    assert data.count('href="/mirrors?page_size=9&amp;page_number=2') == 1

    output = client.get("/mirrors?page_size=9&page_number=2", follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert data.count("mirror-row") == 9
    assert data.count("page-link") == 3
    assert data.count('href="/mirrors?page_size=9&amp;page_number=1') == 1
    assert data.count('href="/mirrors?page_size=9&amp;page_number=3') == 1


def test_mysite(client):
    """Test the mysite endpoint."""
    output = client.get("/site/mine")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/site/mine" in data


def test_mysite_auth(client, user):
    output = client.get("/site/mine")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "1 site" in data


def test_all_sites(client):
    """Test the all_sites endpoint."""
    output = client.get("/admin/all_sites")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/admin/all_sites" in data


def test_all_sites_auth(client, user):
    output = client.get("/admin/all_sites")
    assert output.status_code == 302
    output = client.get("/admin/all_sites", follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">You are not an admin</div>' in data
    assert "<title>Home - MirrorManager</title>" in data
    assert '<a class="nav-link color-white" href="/mirrors">Mirrors</a>' in data


def test_all_sites_auth_admin(client, admin_user):
    output = client.get("/admin/all_sites")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<title>Home - MirrorManager</title>" in data
    assert '<a class="nav-link color-white" href="/mirrors">Mirrors</a>' in data
    assert "<h2>Admin - List all Sites</h2>" in data
    assert "2 sites" in data


def test_site_new(client):
    """Test the site_new endpoint."""
    output = client.get("/site/new")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/site/new" in data


def test_site_new_auth(client, user):
    output = client.get("/site/new")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<title>New Site - MirrorManager</title>" in data
    assert "<h4>Export Compliance</h4>" in data
    assert '<label class="form-label" for="name">Site name</label>' in data
    assert '<a class="nav-link color-white" href="/mirrors">Mirrors</a>' in data

    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    post_data = {
        "name": "pingoured.fr",
        "password": "foobar",
        "org_url": "http://pingoured.fr",
        "admin_active": True,
        "user_active": True,
    }

    # Check CSRF protection

    output = client.post("/site/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<title>New Site - MirrorManager</title>" in data
    assert "<h4>Export Compliance</h4>" in data
    assert '<label class="form-label" for="name">Site name</label>' in data
    assert '<a class="nav-link color-white" href="/mirrors">Mirrors</a>' in data

    # Create the new site

    post_data["csrf_token"] = csrf_token

    output = client.post("/site/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Site added</div>' in data
    assert '<div class="toast-body">pingou added as an admin</div>' in data
    assert "<h2>Fedora Public Active Mirrors</h2>" in data

    output = client.get("/site/mine")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "2 sites" in data


def test_site_view(client):
    """Test the site_view endpoint."""
    output = client.get("/site/2")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/site/2" in data


def test_site_view_dialogs_escape_names(client, user, db):
    """A quote in a host name or a username cannot end the confirm() string."""
    get_host(db, 2).name = "mirror'2.example.test"
    db.add(model.SiteAdmin(username="o'brien", site_id=2))
    db.commit()

    output = client.get("/site/2")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert (
        "onclick='return confirm(\"You sure you want to delete the "
        "mirror\\u00272.example.test host?\");'"
    ) in data
    assert (
        "onclick='return confirm(\"You sure you want to remove o\\u0027brien as an admin?\");'"
    ) in data
    assert "confirm('You sure you want to delete the mirror" not in data
    assert "confirm('You sure you want to remove o" not in data


def test_site_view_auth(client, user):
    output = client.get("/site/100")
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Site not found</p>" in data

    # Test if accessing other sites is not allowed
    output = client.get("/site/1")
    assert output.status_code == 403

    output = client.get("/site/2")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-globe"></span> test-mirror2</h2>' in data
    assert "kevin" in data
    assert "mirror2.localhost</a>" in data

    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    # Incomplete input
    post_data = {
        "name": "test-mirror2.1",
    }

    output = client.post("/site/2", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-globe"></span> test-mirror2</h2>' in data
    assert "kevin" in data
    assert data.count("field is required.") == 2

    post_data = {
        "name": "test-mirror2.1",
        "password": "test_password2",
        "org_url": "http://getfedora.org",
        "admin_active": True,
        "user_active": True,
    }

    # Check CSRF protection

    output = client.post("/site/2", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-globe"></span> test-mirror2</h2>' in data
    assert "kevin" in data

    # Update site

    post_data["csrf_token"] = csrf_token

    output = client.post("/site/2", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<h2>Fedora Public Active Mirrors</h2>" in data
    assert '<div class="toast-body">Site Updated</div>' in data

    # Check after the edit
    output = client.get("/site/2")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "test-mirror2.1</h2>" in data
    assert "kevin" in data
    assert "mirror2.localhost</a>" in data


def test_host_new(client):
    """Test the host_new endpoint."""
    output = client.get("/host/2/new")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/host/2/new" in data


def test_host_new_auth(client, user):
    # Invalid site identifier
    output = client.get("/host/100/new")
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Site not found</p>" in data

    # Check before adding the host
    output = client.get("/site/2")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-globe"></span> test-mirror2</h2>' in data
    assert "kevin" in data
    assert "mirror2.localhost</a>" in data
    assert "pingoured.fr</a>" not in data

    # Test host_new
    output = client.get("/host/2/new")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<title>New Host - MirrorManager</title>" in data
    assert '<h6 class="mb-0">Add New Host</h6>' in data

    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    post_data = {
        "name": "pingoured.fr",
        "admin_active": True,
        "user_active": True,
        "country": "FR",
        "bandwidth_int": 100,
        "asn_clients": True,
        "max_connections": 3,
    }

    # Check CSRF protection

    output = client.post("/host/2/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<title>New Host - MirrorManager</title>" in data
    assert '<h6 class="mb-0">Add New Host</h6>' in data

    # Create Host

    post_data["csrf_token"] = csrf_token

    output = client.post("/host/2/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Host added</div>' in data
    assert '<h2 class="mb-0"><span class="fa fa-globe"></span> test-mirror2</h2>' in data
    assert "kevin" in data
    assert "mirror2.localhost</a>" in data
    assert "pingoured.fr</a>" in data

    # Try creating the same host -- will fail
    output = client.post("/host/2/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Could not create the new host</div>' in data


def test_host_new_lowercase_country(client, user, db):
    """A country code entered in lower case is stored in upper case."""
    output = client.get("/host/2/new")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    post_data = {
        "name": "lowercase.example.com",
        "admin_active": True,
        "user_active": True,
        "country": "se",
        "bandwidth_int": 100,
        "asn_clients": True,
        "max_connections": 3,
        "csrf_token": csrf_token,
    }
    output = client.post("/host/2/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Host added</div>' in data

    host = db.query(model.Host).filter(model.Host.name == "lowercase.example.com").one()
    assert host.country == "SE"


def test_siteadmin_new(client):
    """Test the siteadmin_new endpoint."""
    output = client.get("/site/2/admin/new")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/site/2/admin/new" in data


def test_siteadmin_new_auth(client, user):
    # Invalid site identifier
    output = client.get("/site/100/admin/new")
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Site not found</p>" in data

    # Check before adding the host
    output = client.get("/site/2")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-globe"></span> test-mirror2</h2>' in data
    assert "kevin" in data
    assert 'action="/site/2/admin/5/delete">' not in data
    assert "skvidal" not in data

    # Test host_new
    output = client.get("/site/2/admin/new")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<title>New Site Admin - MirrorManager</title>" in data
    assert '<h6 class="mb-0">Add Site admin to site: test-mirror2</h6>' in data

    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    post_data = {
        "username": "skvidal",
    }

    # Check CSRF protection

    output = client.post("/site/2/admin/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<title>New Site Admin - MirrorManager</title>" in data
    assert '<h6 class="mb-0">Add Site admin to site: test-mirror2</h6>' in data

    # Create Admin

    post_data["csrf_token"] = csrf_token

    output = client.post("/site/2/admin/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Site Admin added</div>' in data
    assert '<h2 class="mb-0"><span class="fa fa-globe"></span> test-mirror2</h2>' in data
    assert "kevin" in data
    assert 'action="/site/2/admin/3/delete">' in data
    assert "skvidal" in data


def test_siteadmin_delete(client):
    """Test the siteadmin_delete endpoint."""
    output = client.post("/site/2/admin/3/delete")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/site/2/admin/3/delete" in data


def test_siteadmin_delete_auth(client, user):
    # Check before adding the host
    output = client.get("/site/2")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-globe"></span> test-mirror2</h2>' in data
    assert "kevin" in data
    assert 'action="/site/2/admin/3/delete">' in data
    assert data.count("</span> ralph") == 1

    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    post_data = {}

    # Check CSRF protection

    output = client.post("/site/2/admin/3/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-globe"></span> test-mirror2</h2>' in data
    assert "kevin" in data
    assert 'action="/site/2/admin/3/delete">' in data
    assert data.count("</span> ralph") == 1

    # Delete Site Admin

    post_data["csrf_token"] = csrf_token

    # Invalid site identifier
    output = client.post("/site/100/admin/3/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Site not found</p>" in data

    # Invalid site admin identifier
    output = client.post("/site/2/admin/9/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Site Admin not found</p>" in data

    # Valid site admin but not for this site
    output = client.post("/site/2/admin/1/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Site Admin not related to this Site</p>" in data

    # Delete Site Admin
    output = client.post("/site/2/admin/3/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-globe"></span> test-mirror2</h2>' in data
    assert "kevin" in data
    assert 'action="/site/2/admin/3/delete">' not in data
    assert data.count("</span> ralph") == 0

    # Trying to delete the only admin
    output = client.post("/site/2/admin/4/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert (
        '<div class="toast-body">There is only one admin set, you cannot ' "delete it.</div>"
    ) in data


def test_host_view(client):
    """Test the host_view endpoint."""
    output = client.get("/host/5")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/host/5" in data


@pytest.mark.parametrize(
    "url",
    [
        "/host/abc",
        "/host/2/category/abc/dirs",
        "/host/2/category/abc/delete",
    ],
)
def test_host_urls_reject_a_non_numeric_id(client, user, url):
    output = client.get(url)
    assert output.status_code == 404


def test_host_view_auth(client, user):
    output = client.get("/host/50")
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host not found</p>" in data

    # Test if accessing other hosts is not allowed
    output = client.get("/host/3")
    assert output.status_code == 403

    output = client.get("/host/2")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> mirror2.localhost' in data

    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    # Incomplete input
    post_data = {
        "name": "private.localhost.1",
    }

    output = client.post("/host/2", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> mirror2.localhost' in data
    assert data.count("field is required.") == 3

    post_data = {
        "name": "private.localhost.1",
        "admin_active": True,
        "user_active": True,
        "country": "NL",
        "bandwidth_int": 100,
        "asn_clients": True,
        "max_connections": 10,
        "comment": "My own private mirror",
    }

    # Check CSRF protection

    output = client.post("/host/2", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> mirror2.localhost' in data

    # Update site

    post_data["csrf_token"] = csrf_token

    output = client.post("/host/2", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> private.localhost.1' in data


def test_host_view_auto_disabled(client, user, db):
    """The host page shows when the crawler disabled the host, enabling the host forgets it."""
    host = db.get(model.Host, 2)
    host.user_active = False
    host.auto_disabled_at = datetime(2026, 10, 22, 16, 40)
    db.commit()

    output = client.get("/host/2")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<strong>Disabled by the crawler:</strong> 2026-10-22 16:40" in data

    post_data = {
        "name": "mirror2.localhost",
        "country": "FR",
        "bandwidth_int": 100,
        "max_connections": 10,
        "csrf_token": data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0],
    }
    output = client.post("/host/2", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    db.refresh(host)
    assert host.user_active is False
    assert host.auto_disabled_at == datetime(2026, 10, 22, 16, 40)

    post_data["user_active"] = True
    output = client.post("/host/2", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    assert "Disabled by the crawler" not in output.get_data(as_text=True)
    db.refresh(host)
    assert host.user_active is True
    assert host.auto_disabled_at is None


def test_host_netblock_new(client):
    """Test the host_netblock_new endpoint."""
    output = client.get("/host/3/netblock/new")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/host/3/netblock/new" in data


def test_host_netblock_new_auth(client, another_user):
    output = client.get("/host/50/netblock/new")
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host not found</p>" in data

    output = client.get("/host/3/netblock/new")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h6 class="mb-0">Add host netblock</h6>' in data
    assert "<title>New Host netblock - MirrorManager</title>" in data
    assert 'action="/host/3/host_netblock/2/delete">' not in data

    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    post_data = {
        "netblock": "192.168.0.0/24",
        "name": "home network",
    }

    # Check CSRF protection

    output = client.post("/host/3/netblock/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h6 class="mb-0">Add host netblock</h6>' in data
    assert "<title>New Host netblock - MirrorManager</title>" in data
    assert 'action="/host/3/host_netblock/1/delete">' not in data

    # Update site

    post_data["csrf_token"] = csrf_token

    output = client.post("/host/3/netblock/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Host netblock added</div>' in data
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> private.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert 'action="/host/3/host_netblock/2/delete">' in data


def test_host_netblock_delete(client):
    """Test the host_netblock_delete endpoint."""
    output = client.post("/host/3/host_netblock/1/delete")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/host/3/host_netblock/1/delete" in data


def test_host_netblock_delete_auth(client, another_user):
    # Check before adding the host
    output = client.get("/host/3")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> private.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert 'action="/host/3/host_netblock/1/delete">' in data

    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    post_data = {}

    # Check CSRF protection

    output = client.post("/host/3/host_netblock/1/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> private.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert 'action="/host/3/host_netblock/1/delete">' in data

    # Delete Site Admin

    post_data["csrf_token"] = csrf_token

    # Invalid site identifier
    output = client.post("/host/100/host_netblock/1/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host not found</p>" in data

    # Invalid site admin identifier
    output = client.post("/host/3/host_netblock/2/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host netblock not found</p>" in data

    # Invalid Host/netblock association
    output = client.post("/host/1/host_netblock/1/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host netblock not associated with this host</p>" in data
    # Verify netblock is still there
    output = client.get("/host/3")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert 'action="/host/3/host_netblock/1/delete">' in data

    # Delete Site Admin
    output = client.post("/host/3/host_netblock/1/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Host netblock deleted</div>' in data
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> private.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert 'action="/host/3/host_netblock/1/delete">' not in data


def test_host_asn_new(client):
    """Test the host_asn_new endpoint."""
    output = client.get("/host/3/asn/new")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/host/3/asn/new" in data


def test_host_asn_new_auth(client, admin_user):
    output = client.get("/host/50/asn/new")
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host not found</p>" in data

    output = client.get("/host/3/asn/new")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h6 class="mb-0">Add host Peer ASNs</h6>' in data
    assert "<title>New Host Peer ASN - MirrorManager</title>" in data
    assert 'action="/host/3/host_asn/2/delete">' not in data

    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    post_data = {
        "asn": "192168",
        "name": "ASN pingoured",
    }

    # Check CSRF protection

    output = client.post("/host/3/asn/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h6 class="mb-0">Add host Peer ASNs</h6>' in data
    assert "<title>New Host Peer ASN - MirrorManager</title>" in data
    assert 'action="/host/3/host_asn/2/delete">' not in data

    # Update site

    post_data["csrf_token"] = csrf_token

    output = client.post("/host/3/asn/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Host Peer ASN added</div>' in data
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> private.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert 'action="/host/3/host_asn/2/delete">' in data


def test_host_asn_delete(client):
    """Test the host_asn_delete endpoint."""
    output = client.post("/host/3/host_asn/1/delete")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/host/3/host_asn/1/delete" in data


def test_host_asn_delete_auth(client, admin_user):
    # Check before adding the host
    output = client.get("/host/3")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> private.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert 'action="/host/3/host_asn/1/delete">' in data

    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    post_data = {}

    # Check CSRF protection

    output = client.post("/host/3/host_asn/1/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> private.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert 'action="/host/3/host_asn/1/delete">' in data

    # Delete Host ASN

    post_data["csrf_token"] = csrf_token

    # Invalid site identifier
    output = client.post("/host/100/host_asn/1/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host not found</p>" in data

    # Invalid Host ASN identifier
    output = client.post("/host/3/host_asn/2/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host Peer ASN not found</p>" in data

    # Invalid Host/ASN association
    output = client.post("/host/1/host_asn/1/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host Peer ASN not associated with this host</p>" in data
    # Verify ASN is still there
    output = client.get("/host/3")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert 'action="/host/3/host_asn/1/delete">' in data

    # Delete Host ASN
    output = client.post("/host/3/host_asn/1/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Host Peer ASN deleted</div>' in data
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> private.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert 'action="/host/3/host_asn/1/delete">' not in data


def test_host_country_new(client):
    """Test the host_country_new endpoint."""
    output = client.get("/host/5/country/new")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/host/5/country/new" in data


def test_host_country_new_auth(client, another_user):
    output = client.get("/host/50/country/new")
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host not found</p>" in data

    output = client.get("/host/3/country/new")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h6 class="mb-0">Add host country allowed</h6>' in data
    assert "<title>New Host Country - MirrorManager</title>" in data
    assert 'action="/host/3/host_country/3/delete">' not in data

    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    post_data = {
        "country": "GB",
    }

    # Check CSRF protection

    output = client.post("/host/3/country/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h6 class="mb-0">Add host country allowed</h6>' in data
    assert "<title>New Host Country - MirrorManager</title>" in data
    assert 'action="/host/3/host_country/3/delete">' not in data

    # Invalid Country code

    post_data["csrf_token"] = csrf_token

    output = client.post("/host/3/country/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Invalid country code</div>' in data
    assert '<h6 class="mb-0">Add host country allowed</h6>' in data
    assert "<title>New Host Country - MirrorManager</title>" in data
    assert 'action="/host/3/host_country/3/delete">' not in data

    # Create Country

    post_data["country"] = "FR"

    output = client.post("/host/3/country/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Host Country added</div>' in data
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> private.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert 'action="/host/3/host_country/34/delete">' in data


def test_host_country_new_lowercase(client, another_user):
    """A country code entered in lower case matches the country table."""
    output = client.get("/host/3/country/new")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    post_data = {
        "country": "fr",
        "csrf_token": csrf_token,
    }
    output = client.post("/host/3/country/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Host Country added</div>' in data


def test_host_country_delete(client):
    """Test the host_country_delete endpoint."""
    output = client.post("/host/1/host_country/1/delete")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/host/1/host_country/1/delete" in data


def test_host_country_delete_auth(client, another_user):
    # Check before adding the host
    output = client.get("/host/1")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> mirror.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert 'action="/host/1/host_country/1/delete">' in data

    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    post_data = {}

    # Check CSRF protection

    output = client.post("/host/1/host_country/1/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> mirror.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert 'action="/host/1/host_country/1/delete">' in data

    # Delete Host Country

    post_data["csrf_token"] = csrf_token

    # Invalid site identifier
    output = client.post("/host/100/host_country/1/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host not found</p>" in data

    # Invalid Host Country identifier
    output = client.post("/host/1/host_country/500/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host Country not found</p>" in data

    # Invalid Host/Country association
    output = client.post("/host/1/host_country/3/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host Country not associated with this host</p>" in data
    # Verify Country is still there
    output = client.get("/host/3")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert 'action="/host/3/host_country/3/delete">' in data

    # Delete Host Country
    output = client.post("/host/1/host_country/1/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Host Country deleted</div>' in data
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> mirror.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert 'action="/host/1/host_country/1/delete">' not in data


def test_host_acl_ip_delete_auth(client, another_user, hostaclip, db):
    # Check before adding the host
    output = client.get("/host/1")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> mirror.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert db.get(model.HostAclIp, 1) is not None

    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    post_data = {}

    # Check CSRF protection

    output = client.post("/host/1/host_acl_ip/1/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> mirror.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert db.get(model.HostAclIp, 1) is not None

    # Delete Host ACL IP

    post_data["csrf_token"] = csrf_token

    # Invalid site identifier
    output = client.post("/host/100/host_acl_ip/1/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host not found</p>" in data

    # Invalid Host ACL IP identifier
    output = client.post("/host/1/host_acl_ip/200/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host ACL IP not found</p>" in data

    # Invalid Host/ACL IP association
    output = client.post("/host/3/host_acl_ip/1/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host ACL IP not associated with this host</p>" in data
    # Verify ACL IP is still there
    assert db.get(model.HostAclIp, 1) is not None

    # Delete Host ACL IP
    output = client.post("/host/1/host_acl_ip/1/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Host ACL IP deleted</div>' in data
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> mirror.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert db.get(model.HostAclIp, 1) is None


def test_host_category_new(client):
    """Test the host_category_new endpoint."""
    output = client.get("/host/5/category/new")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/host/5/category/new" in data


def test_host_category_new_auth(client, user):
    output = client.get("/host/50/category/new")
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host not found</p>" in data

    output = client.get("/host/2/category/new")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h6 class="mb-0">Add host category</h6>' in data
    assert "<title>New Host Category - MirrorManager</title>" in data
    assert 'action="/host/2/category/1/delete">' not in data

    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    post_data = {
        "category_id": "Fedora Linux",
    }

    # Invalid input

    output = client.post("/host/2/category/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h6 class="mb-0">Add host category</h6>' in data
    assert "<title>New Host Category - MirrorManager</title>" in data
    assert 'action="/host/2/category/1/delete">' not in data
    assert "Invalid Choice: could not coerce" in data

    # Check CSRF protection

    output = client.post("/host/2/category/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h6 class="mb-0">Add host category</h6>' in data
    assert "<title>New Host Category - MirrorManager</title>" in data
    assert 'action="/host/2/category/1/delete">' not in data

    # Delete before adding

    post_data["csrf_token"] = csrf_token

    output = client.post("/host/2/category/4/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 200

    # Add Category

    post_data["csrf_token"] = csrf_token
    post_data["category_id"] = "2"

    output = client.post("/host/2/category/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Host Category added</div>' in data
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> mirror2.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data

    # Try adding the same Category -- fails

    output = client.post("/host/2/category/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Could not add Category to the host</div>' in data
    assert '<h6 class="mb-0">Add host category</h6>' in data
    assert "<title>New Host Category - MirrorManager</title>" in data
    assert 'action="/host/2/category/1/delete">' not in data

    # Check host after adding the category
    output = client.get("/host/2")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> mirror2.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert 'action="/host/2/category/3/delete">' in data


def test_host_category_new_as_admin(client):
    """Test the host_category_new endpoint."""
    output = client.get("/host/5/category/new")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/host/5/category/new" in data


def test_host_category_new_as_admin_auth(client, admin_user):
    output = client.get("/host/50/category/new")
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host not found</p>" in data

    output = client.get("/host/2/category/new")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h6 class="mb-0">Add host category</h6>' in data
    assert "<title>New Host Category - MirrorManager</title>" in data
    assert 'action="/host/2/category/1/delete">' not in data

    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    post_data = {}
    post_data["csrf_token"] = csrf_token
    output = client.post("/host/2/category/4/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 200

    # Add Category

    post_data["csrf_token"] = csrf_token
    # 3 is an admin only category
    post_data["category_id"] = "3"

    output = client.post("/host/2/category/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Host Category added</div>' in data
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> mirror2.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data

    # Try adding the same Category -- fails

    output = client.post("/host/2/category/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Could not add Category to the host</div>' in data
    assert '<h6 class="mb-0">Add host category</h6>' in data
    assert "<title>New Host Category - MirrorManager</title>" in data
    assert 'action="/host/2/category/1/delete">' not in data


def test_host_category_delete(client):
    """Test the host_category_delete endpoint."""
    output = client.post("/host/1/category/1/delete")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/host/1/category/1/delete" in data


def test_host_category_delete_auth(client, user):
    # Check before deleting the category
    output = client.get("/host/2")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> mirror2.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert 'action="/host/2/category/3/delete">' in data

    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    post_data = {}

    # Check CSRF protection

    output = client.post("/host/2/category/1/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> mirror2.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert 'action="/host/2/category/3/delete">' in data

    # Delete Host Category

    post_data["csrf_token"] = csrf_token

    # Invalid site identifier
    output = client.post("/host/500/category/5/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host not found</p>" in data

    # Invalid Host Category identifier
    output = client.post("/host/2/category/500/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host/Category not found</p>" in data

    # Invalid Host/Category association
    output = client.post("/host/2/category/1/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Category not associated with this host</p>" in data

    # Delete Host Category
    output = client.post("/host/2/category/3/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Host Category deleted</div>' in data
    assert '<h2 class="mb-0"><span class="fa fa-server"></span> mirror2.localhost' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert 'action="/host/2/category/1/delete">' not in data


def test_host_category_url_new(client):
    """Test the host_category_url_new endpoint."""
    output = client.get("/host/1/category/1/url/new")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/host/1/category/1/url/new" in data


def test_host_category_url_new_auth(client, user):
    output = client.get("/host/50/category/500/url/new")
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host not found</p>" in data

    output = client.get("/host/2/category/500/url/new")
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host/Category not found</p>" in data

    output = client.get("/host/2/category/1/url/new")
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Category not associated with this host</p>" in data

    output = client.get("/host/2/category/3/url/new")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h6 class="mb-0">Add host category URL</h6>' in data
    assert "<title>New Host Category URL - MirrorManager</title>" in data
    assert 'action="/host/2/category/3/url/5/delete">' not in data

    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    post_data = {
        "url": "http://pingoured.fr/pub/Fedora/",
    }

    # Check CSRF protection

    output = client.post("/host/2/category/3/url/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h6 class="mb-0">Add host category URL</h6>' in data
    assert "<title>New Host Category URL - MirrorManager</title>" in data
    assert 'action="/host/2/category/3/url/5/delete">' not in data

    # Add Host Category URL

    post_data["csrf_token"] = csrf_token

    output = client.post("/host/2/category/3/url/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Host Category URL added</div>' in data
    assert '<h2 class="mb-0"><span class="fa fa-server"></span>' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert 'action="/host/2/category/3/url/38/delete">' in data

    # Try adding the same Host Category URL -- fails

    post_data["csrf_token"] = csrf_token

    output = client.post("/host/2/category/3/url/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "URL Not Added: http://pingoured.fr/pub/Fedora already exists on Fedora Linux" in data
    assert '<h2 class="mb-0"><span class="fa fa-server"></span>' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert 'action="/host/2/category/3/url/38/delete">' in data

    # Try adding the same URL to another category of the same host -- fails

    output = client.post("/host/2/category/4/url/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert (
        "URL Not Added: http://pingoured.fr/pub/Fedora already exists on Fedora Linux of this host"
    ) in data
    assert "Could not add Category URL to the host" not in data

    # Try adding a URL that belongs to another host -- fails

    post_data["url"] = "http://infrastructure.fedoraproject.org/pub/fedora/linux"
    output = client.post("/host/2/category/3/url/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert (
        "URL Not Added: http://infrastructure.fedoraproject.org/pub/fedora/linux"
        " is already used by another host"
    ) in data
    assert "Could not add Category URL to the host" not in data
    # The message must not reveal which host uses the URL.
    assert "mirror.localhost" not in data


def test_host_category_url_new_strips_whitespace(client, user, db):
    """Whitespace around a pasted URL does not make the URL invalid."""
    output = client.get("/host/2/category/3/url/new")
    data = output.get_data(as_text=True)
    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    post_data = {
        "url": "  https://mirror.example.test/pub/fedora/linux/ \t",
        "csrf_token": csrf_token,
    }
    output = client.post("/host/2/category/3/url/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Host Category URL added</div>' in data
    urls = [url.url for url in mirrormanager2.lib.get_host_category(db, 3).urls]
    assert "https://mirror.example.test/pub/fedora/linux" in urls


@pytest.mark.parametrize(
    "url,message",
    [
        ("rsync://mirror.example.test/fedora/linux/", "Host Category URL added"),
        ("rsync://mirror.example.test/fedora/linux", "Host Category URL added"),
        ("http://mirror.example.test/pub/fedora/linux/", "Host Category URL added"),
        # MM_PROTOCOL_REGEX excludes ftp by default
        ("ftp://mirror.example.test/pub/fedora/linux/", "Unsupported URL"),
        ("gopher://mirror.example.test/pub/fedora/linux/", "Invalid URL."),
        ("mirror.example.test::fedora", "Invalid URL."),
    ],
)
def test_host_category_url_new_schemes(client, user, url, message):
    output = client.get("/host/2/category/3/url/new")
    data = output.get_data(as_text=True)
    post_data = {
        "url": url,
        "csrf_token": data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0],
    }
    output = client.post("/host/2/category/3/url/new", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    assert message in output.get_data(as_text=True)


def test_host_category_url_delete_dialog_names_the_url(client, user, db):
    """The confirmation names the URL, and a quote in it cannot end the string."""
    db.add(
        model.HostCategoryUrl(
            host_category_id=3, url="https://mirror.example.test/it's", private=False
        )
    )
    db.commit()

    output = client.get("/host/2")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert (
        "onclick='return confirm(\"You sure you want to delete this URL?\\n\\n"
        "https://infrastructure.fedoraproject.org/pub/fedora/linux\");'"
    ) in data
    assert (
        "onclick='return confirm(\"You sure you want to delete this URL?\\n\\n"
        "https://mirror.example.test/it\\u0027s\");'"
    ) in data
    assert "confirm('You sure you want to delete this URL?');" not in data


@pytest.fixture()
def hc3_dirs(db):
    """Add a stale row and an up-to-date row with HTML in its path to HostCategory 3.

    HostCategory 3 of host 2 already has two up-to-date rows from the
    hostcategorydir fixture.
    """
    db.add(
        model.HostCategoryDir(
            host_category_id=3, directory_id=2, path="pub/fedora/linux/extras", up2date=False
        )
    )
    db.add(model.HostCategoryDir(host_category_id=3, directory_id=3, path="<b>x</b>", up2date=True))
    db.commit()


def test_host_view_loads_directories_on_demand(client, user, hc3_dirs):
    """The host page counts the up-to-date directories but does not list them."""
    output = client.get("/host/2")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert (
        'Up-to-Date Directories this host carries <span class="badge bg-primary">3</span>'
    ) in data
    assert 'data-dirs-url="/host/2/category/3/dirs"' in data
    assert "pub/fedora/linux/releases/27/extramirror3" not in data


def test_host_category_dirs(client):
    output = client.get("/host/2/category/3/dirs")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/host/2/category/3/dirs" in data


def test_host_category_dirs_auth(client, user, hc3_dirs):
    output = client.get("/host/50/category/3/dirs")
    assert output.status_code == 404
    assert "<p>Host not found</p>" in output.get_data(as_text=True)

    output = client.get("/host/1/category/1/dirs")
    assert output.status_code == 403

    output = client.get("/host/2/category/500/dirs")
    assert output.status_code == 404
    assert "<p>Host/Category not found</p>" in output.get_data(as_text=True)

    output = client.get("/host/2/category/1/dirs")
    assert output.status_code == 404
    assert "<p>Category not associated with this host</p>" in output.get_data(as_text=True)

    output = client.get("/host/2/category/3/dirs")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<html" not in data
    assert data.split() == [
        "<ul>",
        "<li>&lt;b&gt;x&lt;/b&gt;</li>",
        "<li>pub/fedora/linux/releases/27</li>",
        "<li>pub/fedora/linux/releases/27/extramirror3</li>",
        "</ul>",
    ]


def test_host_category_url_delete(client):
    """Test the host_category_url_delete endpoint."""
    output = client.post("/host/1/category/1/url/3/delete")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/host/1/category/1/url/3/delete" in data


def test_host_category_url_delete_auth(client, user):
    # Check before deleting the category URL
    output = client.get("/host/2")
    assert output.status_code == 200
    data = output.get_data(as_text=True)

    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    post_data = {}

    # Check CSRF protection

    output = client.post("/host/2/category/3/url/5/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<h2 class="mb-0"><span class="fa fa-server"></span>' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert 'action="/host/2/category/3/url/5/delete">' in data

    # Delete Host Category URL

    post_data["csrf_token"] = csrf_token

    # Invalid site identifier
    output = client.post("/host/500/category/5/url/5/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host not found</p>" in data

    # Invalid Host Category identifier
    output = client.post("/host/2/category/50/url/5/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host/Category not found</p>" in data

    # Invalid Host/Category association
    output = client.post("/host/2/category/3/url/4/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Category URL not associated with this host</p>" in data

    # Invalid Category/URL
    output = client.post("/host/2/category/3/url/50/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host category URL not found</p>" in data

    # Invalid Category/URL association
    output = client.post("/host/2/category/2/url/4/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Category not associated with this host</p>" in data

    # Delete Host Category URL
    output = client.post("/host/2/category/3/url/5/delete", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">Host category URL deleted</div>' in data
    assert '<h2 class="mb-0"><span class="fa fa-server"></span>' in data
    assert "<title>Host - MirrorManager</title>" in data
    assert 'action="/host/2/category/3/url/5/delete">' not in data


def test_auth_logout(client):
    """Test the auth_logout endpoint."""
    output = client.get("/logout")
    assert output.status_code == 302

    output = client.get("/logout", follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<h2>Fedora Public Active Mirrors</h2>" in data


def test_auth_logout_auth(client, user):
    output = client.get("/logout")
    assert output.status_code == 302

    output = client.get("/logout", follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert '<div class="toast-body">You were successfully logged out.</div>' in data
    assert "<h2>Fedora Public Active Mirrors</h2>" in data


def test_toggle_private_flag_host(client):
    """
    Test that the toggling of the private flag in the host
    deletes all host category directories.
    """
    output = client.get("/host/2")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/host/2" in data


def test_toggle_private_flag_host_auth(client, user):
    output = client.get("/host/50")
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host not found</p>" in data

    output = client.get("/host/2/category/3/dirs")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "pub/fedora/linux/releases/27" in data

    output = client.get("/host/2")
    data = output.get_data(as_text=True)
    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    # Toggle private flag -> private: True
    post_data = {
        "name": "mirror2.localhost",
        "admin_active": True,
        "private": True,
        "user_active": True,
        "country": "FR",
        "bandwidth_int": 100,
        "asn_clients": True,
        "max_connections": 10,
        "csrf_token": csrf_token,
    }

    output = client.post("/host/2", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)

    output = client.get("/host/2/category/3/dirs")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    # Make sure the host_category_directory is gone
    assert "pub/fedora/linux/releases/27" not in data


def test_toggle_private_flag_host_auth_more(client, user, db, hostcategorydir_one_more):
    # Get the CSRF
    output = client.get("/host/2")
    data = output.get_data(as_text=True)
    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]
    # Mark the host as private
    hostobj = get_host(db, 2)
    hostobj.private = True
    db.commit()
    # Check the setup is good
    output = client.get("/host/2/category/3/dirs")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "pub/fedora/linux/updates/testing/26/x86_64" in data

    # Toggle private flag -> private: False (or rather None)
    post_data = {
        "name": "mirror2.localhost",
        "admin_active": True,
        "private": None,
        "user_active": True,
        "country": "FR",
        "bandwidth_int": 100,
        "asn_clients": True,
        "max_connections": 10,
        "csrf_token": csrf_token,
    }

    # output = client.post('/host/2', data=post_data, follow_redirects=True)
    output = client.post("/host/2", data=post_data)
    assert output.status_code == 302
    # data = output.get_data(as_text=True)
    # print(data)

    output = client.get("/host/2/category/3/dirs")
    # output = client.get('/host/2')
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    print(data)
    # Make sure the host_category_directory is gone
    assert "pub/fedora/linux/updates/testing/26/x86_64" not in data


def test_toggle_private_flag_site(client):
    """
    Test that the toggling of the private flag in the site
    deletes all host category directories.
    """
    output = client.get("/host/2")
    assert output.status_code == 302
    data = output.get_data(as_text=True)
    assert "/login?next=http://localhost/host/2" in data


def test_toggle_private_flag_site_auth(client, user):
    output = client.get("/host/50")
    assert output.status_code == 404
    data = output.get_data(as_text=True)
    assert "<p>Host not found</p>" in data

    output = client.get("/host/2/category/3/dirs")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "pub/fedora/linux/releases/27" in data


def test_toggle_private_flag_site_auth_more(client, user, hostcategorydir_even_more):
    # more test data
    output = client.get("/host/2")
    data = output.get_data(as_text=True)
    csrf_token = data.split('name="csrf_token" type="hidden" value="')[1].split('">')[0]

    output = client.get("/host/2/category/3/dirs")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "pub/fedora/linux/updates/testing/27/x86_64" in data

    post_data = {
        "name": "test-mirror2.1",
        "password": "test_password2",
        "org_url": "http://getfedora.org",
        "admin_active": True,
        "user_active": True,
        "private": True,
        "csrf_token": csrf_token,
    }

    output = client.post("/site/2", data=post_data, follow_redirects=True)
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<h2>Fedora Public Active Mirrors</h2>" in data
    assert '<div class="toast-body">Site Updated</div>' in data

    output = client.get("/host/2/category/3/dirs")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    # Make sure the host_category_directory is gone
    assert "pub/fedora/linux/updates/testing/27/x86_64" not in data


def test_list_mirrors_country_is_the_mirror_location(client, db):
    """The country filter must match where the mirror is, not who it serves.

    The host_country table lists the countries a mirror is willing to serve, it has
    nothing to do with the country the mirror is hosted in.
    """
    # This host is in the US and is the only mirror listed for Fedora 27 on x86_64 there.
    host = db.get(model.Host, 1)
    assert host.country == "US"
    netherlands = mirrormanager2.lib.get_country_by_name(db, "NL")
    db.add(model.HostCountry(host_id=host.id, country_id=netherlands.id))
    db.commit()

    # Allowing Dutch users does not move the mirror to the Netherlands.
    output = client.get("/mirrors/Fedora/27/x86_64?country=NL")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "There are currently no active mirrors registered for Fedora 27 on x86_64 in NL." in data

    # And it does not remove it from the US either.
    output = client.get("/mirrors/Fedora/27/x86_64?country=US")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "We currently have 1 active mirror for Fedora 27 on x86_64 in US" in data


def test_maps(client):
    """Test the maps endpoint."""
    output = client.get("/maps")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<title>Interactive Map - MirrorManager</title>" in data
    # OpenStreetMap's tile servers block requests without a Referer; the page
    # must send one even behind a proxy that sets Referrer-Policy: same-origin.
    assert '<meta name="referrer" content="strict-origin-when-cross-origin">' in data
    assert "tile.openstreetmap.org" in data


RAW_DATE = datetime(2024, 3, 12, 14, 3, 27, 123456)


def test_host_view_formats_last_crawled(client, user, db):
    host = get_host(db, 2)
    host.last_crawled = RAW_DATE
    db.commit()

    output = client.get("/host/2")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<strong>Last Crawled:</strong>  2024-03-12 14:03 UTC" in data
    assert "14:03:27.123456" not in data


def test_host_view_formats_last_checked_in(client, user, db):
    host = get_host(db, 2)
    host.private = True
    host.last_checked_in = RAW_DATE
    db.commit()

    output = client.get("/host/2")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<strong>Last Checked In:</strong> 2024-03-12 14:03 UTC" in data
    assert "14:03:27.123456" not in data


def test_host_view_never_crawled(client, user):
    output = client.get("/host/2")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "<strong>Last Crawled:</strong>  never" in data


def test_site_view_formats_created_at(client, user, db):
    site = db.get(model.Site, 2)
    site.created_at = RAW_DATE
    db.commit()

    output = client.get("/site/2")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "at <strong>2024-03-12 14:03 UTC</strong>" in data
    assert "14:03:27.123456" not in data


def test_my_sites_formats_last_crawled(client, user, db):
    host = get_host(db, 2)
    host.last_crawled = RAW_DATE
    db.commit()

    output = client.get("/site/mine")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "2024-03-12 14:03 UTC" in data
    assert "14:03:27.123456" not in data


def test_my_sites_never_crawled(client, user):
    output = client.get("/site/mine")
    assert output.status_code == 200
    data = output.get_data(as_text=True)
    assert "never" in data
    assert ">None<" not in data.replace(" ", "").replace("\n", "")
