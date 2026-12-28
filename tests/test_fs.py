import pytest

from mkdf.fs.brace_expansion import brace_expand
from mkdf.fs.path_analyzer import is_dir_path, is_file_path


@pytest.mark.parametrize('pattern, expected', [
    ('test/{a,b,c}', ['test/a', 'test/b', 'test/c']),
    ('app/{api/{models/,views/},frontend/}', ['app/api/models/', 'app/api/views/', 'app/frontend/']),
    ('simple/path', ['simple/path']),
    ('test/{}', ['test/']),
    ('{a,b}-{x,y}-{1,2}', ['a-x-1', 'a-x-2', 'a-y-1', 'a-y-2', 'b-x-1', 'b-x-2', 'b-y-1', 'b-y-2']),
    ('f{1..3}.txt', ['f1.txt', 'f2.txt', 'f3.txt']),
    ('d{a..c}/', ['da/', 'db/', 'dc/']),
])
def test_brace_expand(pattern, expected):
    assert sorted(brace_expand(pattern)) == sorted(expected)


@pytest.mark.parametrize('path, is_file', [
    ('README.md', True),
    ('src/main.py', True),
    ('src/', False),
    ('src', False),
    ('.env', True),
    ('weird.', False),
    ('a/b.c/', False),
])
def test_is_file_path(path, is_file):
    assert is_file_path(path) is is_file
    assert is_dir_path(path) is (not is_file)
