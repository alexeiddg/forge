import feed
import materials
import reserve
import windows


def preview(tenant, cursor, events, orders, recipes, loads, caps):
    return (
        feed.advance(tenant, cursor, events),
        materials.need(orders, recipes),
        windows.over(loads, caps),
    )


def claim(path, tenant, request, orders, recipes):
    return reserve.take(path, tenant, request, materials.need(orders, recipes).items())
