"""Movie entities module."""


class Movie:

    def __init__(self, title: str, year: int, director: str):
        self.title = str(title)
        self.year = int(year)
        self.director = str(director)

    def __repr__(self):
        name = self.__class__.__name__
        title, year, director = self.title, self.year, self.director
        return f"{name}({title=}, {year=}, {director=})"
