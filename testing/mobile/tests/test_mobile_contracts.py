import os
import xml.etree.ElementTree as ET

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))


def test_android_manifest_exists_and_uses_internet():
    manifest = os.path.join(ROOT, "app", "src", "main", "AndroidManifest.xml")
    assert os.path.exists(manifest)
    tree = ET.parse(manifest)
    perms = [el.attrib.get("{http://schemas.android.com/apk/res/android}name") for el in tree.findall("uses-permission")]
    assert "android.permission.INTERNET" in perms


def test_property_listing_model_has_required_fields():
    path = os.path.join(ROOT, "app", "src", "main", "java", "com", "example", "syncmate", "data", "model", "PropertyListing.kt")
    assert os.path.exists(path)
    content = open(path, encoding="utf-8").read()
    for field in ["listingId", "ownerId", "monthlyRentINR", "aiFairRentINR", "scamRiskScore", "status"]:
        assert field in content


def test_explore_and_post_screens_exist():
    base = os.path.join(ROOT, "app", "src", "main", "java", "com", "example", "syncmate", "ui", "screens", "search")
    assert os.path.exists(os.path.join(base, "ExploreScreen.kt"))
    assert os.path.exists(os.path.join(base, "PostListingScreen.kt"))
