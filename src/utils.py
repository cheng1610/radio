def transform(second: str):
    s, v = divmod(second, 60)
    return f"{s}:{v:02}"