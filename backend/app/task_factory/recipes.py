"""Behavioral recipes. Each triple specifies a public API, oracle and independent checks."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Recipe:
    slug: str
    symbol: str
    module: str
    title: str
    contract: str
    implementation: str
    tests: str


RECIPES = [
    Recipe(
        "duration-option",
        "Duration",
        "types",
        "Parse compound durations",
        "Expose click.Duration(), a parameter type returning integer seconds. Accept one or more unsigned integer components with lower-case h, m, s units in strictly descending order. Components can exceed 59. Reject spaces, repeated units, bare numbers, negative or fractional values with BadParameter. A nonnegative integer supplied as a Python default passes through.",
        r"""
class Duration(ParamType):
    name = "duration"

    def convert(self, value, param, ctx):
        import re
        if type(value) is int and value >= 0:
            return value
        if isinstance(value, str):
            match = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?", value, re.ASCII)
            if match and value:
                return sum(int(n or 0) * unit for n, unit in zip(match.groups(), (3600, 60, 1)))
        self.fail("expected a duration such as 2h15m", param, ctx)
""",
        """
def test_compound():
    assert click.Duration().convert("2h17m5s", None, None) == 8225

def test_zero_and_overflow():
    assert click.Duration().convert("70m0s", None, None) == 4200
    assert click.Duration().convert(0, None, None) == 0

def test_invalid():
    for text in ["", "3", "1s2h", "1m2m", "1.5h", "-3s", "2 h"]:
        with pytest.raises(click.BadParameter):
            click.Duration().convert(text, None, None)

def test_option_integration():
    @click.command()
    @click.option("--delay", type=click.Duration())
    def command(delay):
        click.echo(delay)
    assert CliRunner().invoke(command, ["--delay", "7m"]).output.strip() == "420"
""",
    ),
    Recipe(
        "prefix-group",
        "PrefixGroup",
        "core",
        "Resolve unambiguous subcommands",
        "Expose click.PrefixGroup, a Group subclass. Exact names win, including hidden commands. Otherwise resolve a nonempty, case-sensitive prefix among visible commands. Return None on a miss or empty input. Ambiguity must raise UsageError listing matching canonical names in sorted order. Help must continue to list canonical names.",
        """
class PrefixGroup(Group):
    def get_command(self, ctx, cmd_name):
        exact = super().get_command(ctx, cmd_name)
        if exact is not None or not cmd_name:
            return exact
        matches = {}
        for name in self.list_commands(ctx):
            if name.startswith(cmd_name):
                command = super().get_command(ctx, name)
                if command is not None and not command.hidden:
                    matches[name] = command
        if len(matches) > 1:
            ctx.fail("Ambiguous command: " + ", ".join(sorted(matches)))
        return next(iter(matches.values()), None)
""",
        """
def group():
    g = click.PrefixGroup("tools")
    for name in ("deploy", "delete", "del", "secret"):
        g.add_command(click.Command(name, hidden=name=="secret", callback=lambda n=name: click.echo(n)))
    return g

def test_unique():
    assert CliRunner().invoke(group(), ["dep"]).output.strip() == "deploy"

def test_exact():
    assert CliRunner().invoke(group(), ["del"]).output.strip() == "del"

def test_ambiguous():
    result = CliRunner().invoke(group(), ["de"])
    assert result.exit_code == 2
    assert "del, delete, deploy" in result.output

def test_hidden_and_misses():
    g = group()
    ctx = click.Context(g)
    for value in ("sec", "", "DEP", "other"):
        assert g.get_command(ctx, value) is None
    assert g.get_command(ctx,"secret").hidden
""",
    ),
    Recipe(
        "context-value",
        "pass_context_value",
        "decorators",
        "Inject inherited context values",
        "Expose click.pass_context_value(key, *, default=None). Decorated callbacks receive an extra first positional argument. Walk from the current Context toward its parents, using the first Mapping in ctx.obj containing key. Explicit None shadows a parent. Skip non-mappings and fall back to default. Preserve the decorated function name, return value and other arguments.",
        """
def pass_context_value(key, *, default=None):
    from collections.abc import Mapping
    def decorate(fn):
        def wrapper(*args, **kwargs):
            ctx = get_current_context()
            while ctx is not None:
                if isinstance(ctx.obj, Mapping) and key in ctx.obj:
                    return fn(ctx.obj[key], *args, **kwargs)
                ctx = ctx.parent
            return fn(default, *args, **kwargs)
        return update_wrapper(wrapper, fn)
    return decorate
""",
        """
def invoke(parent, child):
    from collections import UserDict
    @click.pass_context_value("region", default="global")
    def describe(region, suffix):
        return region, suffix
    assert describe.__name__ == "describe"
    root = click.Context(click.Command("root"), obj=UserDict(parent))
    with click.Context(click.Command("child"), parent=root, obj=child):
        return describe(suffix="ok")

def test_inherited():
    assert invoke({"region":"west"}, object()) == ("west","ok")

def test_override():
    assert invoke({"region":"west"},{"region":"east"}) == ("east","ok")

def test_shadow_none():
    assert invoke({"region":"west"},{"region":None}) == (None,"ok")

def test_fallback():
    assert invoke({}, {}) == ("global","ok")
""",
    ),
    Recipe(
        "json-lines",
        "echo_json_lines",
        "utils",
        "Stream structured command output",
        "Expose click.echo_json_lines(records, *, file=None, err=False). Consume an iterable once, emitting each value immediately as one compact UTF-8-friendly JSON line via Click output routing. Preserve Unicode characters; reject non-finite numbers. Return the count written, including zero. On an invalid record raise ValueError or TypeError, preserving earlier lines and consuming no later records.",
        """
def echo_json_lines(records, *, file=None, err=False):
    import json
    count = 0
    for value in records:
        line = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        echo(line, file=file, err=err)
        count += 1
    return count
""",
        """
def test_compact_unicode():
    import io
    stream = io.StringIO()
    assert click.echo_json_lines([{"city":"Zürich"},None],file=stream) == 2
    assert stream.getvalue().splitlines() == ['{"city":"Zürich"}','null']

def test_empty():
    assert click.echo_json_lines(iter(())) == 0

def test_lazy_failure():
    import io
    stream = io.StringIO()
    def records():
        yield 1
        assert stream.getvalue().strip() == "1"
        yield float("nan")
        pytest.fail("read beyond invalid record")
    with pytest.raises(ValueError):
        click.echo_json_lines(records(), file=stream)
    assert stream.getvalue().splitlines() == ["1"]

def test_stderr():
    @click.command()
    def command():
        click.echo_json_lines([True], err=True)
    result = CliRunner().invoke(command)
    assert result.stderr.strip() == "true"
    assert result.stdout == ""
""",
    ),
    Recipe(
        "runner-matrix",
        "invoke_matrix",
        "testing",
        "Run isolated CLI scenarios in a matrix",
        "Add CliRunner.invoke_matrix(self, cli, cases). Accept an insertion-ordered mapping from scenario names to argument sequences. Return a dict mapping each name to its Result in input order. Give each invocation its own fresh isolated working directory, restore the original working directory, keep the runner's environment defaults, and continue after normal command failures.",
        """
    def invoke_matrix(self, cli, cases):
        results = {}
        for name, args in cases.items():
            with self.isolated_filesystem():
                results[name] = self.invoke(cli, args)
        return results
""",
        """
def matrix():
    import os
    from pathlib import Path
    @click.command()
    @click.argument("action")
    def cmd(action):
        path = Path("marker")
        if action == "write":
            path.touch()
        if action == "fail":
            raise click.ClickException("expected")
        click.echo(str(path.exists()) + "/" + os.environ["MATRIX_ENV"])
    return CliRunner(env={"MATRIX_ENV":"ok"}).invoke_matrix(cmd, {"a":["write"],"b":["fail"],"c":["read"]})

def test_order_and_continue():
    out = matrix()
    assert list(out) == ["a","b","c"]
    assert [r.exit_code for r in out.values()] == [0,1,0]

def test_isolation():
    out = matrix()
    assert out["a"].output.strip() == "True/ok"
    assert out["c"].output.strip() == "False/ok"

def test_restore_directory():
    from pathlib import Path
    before = Path.cwd()
    matrix()
    assert before == Path.cwd()

def test_empty_matrix():
    assert CliRunner().invoke_matrix(click.Command("x"), {}) == {}
""",
    ),
]
