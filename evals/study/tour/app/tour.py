import labels
import paths
import visits


def preview(edges, source, target, step_free, chunks, options, minutes):
    route = paths.best(edges, source, target, step_free)
    if route is None or route[0] > minutes:
        return None
    return route, labels.read(chunks), visits.choose(options, minutes - route[0])
