"""The worked example of the explanation is what the code really does (FR-06)."""
import contextlib
import io
import re
from pathlib import Path

from educational import demo

EXPLANATION = Path(__file__).parents[2] / "educational" / "README.md"


def blocks(heading):
    """The fenced blocks of one section, as (language, content) pairs."""
    text = EXPLANATION.read_text(encoding="utf-8")
    section = text.split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0]
    return re.findall(r"^```(\w+)\n(.*?)^```$", section, re.MULTILINE | re.DOTALL)


def output_of(function):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        function()
    return out.getvalue()


def test_example_is_the_output_of_the_demonstration():
    [_, (language, shown)] = blocks("A worked example")

    assert language == "text"
    assert shown == output_of(lambda: demo.main(["--seed", "1"]))


def test_decoder_values_are_the_output_of_the_snippet():
    [(first, snippet), (second, shown)] = blocks("Inside the decoder")

    assert (first, second) == ("python", "text")
    assert shown == output_of(lambda: exec(snippet, {}))
