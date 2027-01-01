def permitted(event, grants):
    return event[0] in {workspace for workspace, _ in grants}
