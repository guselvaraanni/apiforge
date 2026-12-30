"""Helpers for demo data. Each item is a dict with an "id"."""


def find_item(items, item_id):
    """Return the item with this id, or None."""
    for item in items:
        if item["id"] == item_id:
            return item
    return None


def add_item(items, data):
    """Add a new item with the next free id."""
    last_id = max((item["id"] for item in items), default=0)
    # "id" goes first in the output, then is set again so data can't override it.
    item = {"id": None, **data}
    item["id"] = last_id + 1
    items.append(item)
    return item


def update_item(item, data):
    """Change some fields of an item. The id stays the same."""
    item.update({**data, "id": item["id"]})
    return item
