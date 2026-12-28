import pytest
from ros_ws.__main__ import parse_args


def test_parse_no_command(capsys):
    """It should print an error message when no command is provided"""
    with pytest.raises(SystemExit) as pytest_wrapped_e:
        parse_args([])
    assert pytest_wrapped_e.type == SystemExit
    assert pytest_wrapped_e.value.code != 0

    captured = capsys.readouterr()
    assert captured.out == ''
    assert 'the following arguments are required' in captured.err


def test_parse_ws_list():
    func, args = parse_args(['list'])
    assert func == 'list_workspaces'
    assert not args.verbose
    assert not args.clean


def test_parse_ws_list_cleanup():
    func, args = parse_args(['list', '--cleanup'])
    assert func == 'list_workspaces'
    assert args.clean


def test_parse_ws_cleanup():
    func, args = parse_args(['cleanup'])
    assert func == 'cleanup'
    assert not args.verbose


def test_parse_ws_list_verbose():
    func, args = parse_args(['--verbose', 'list'])
    assert func == 'list_workspaces'
    assert args.verbose


def test_parse_ws_create():
    func, args = parse_args(['create', '/opt/ros/kinetic'])
    assert func == 'create'
    assert args.extend_path == '/opt/ros/kinetic'
    assert len(vars(args)) == 4


def test_parse_ws_remove():
    func, args = parse_args(['remove', 'jazzy'])
    assert func == 'remove'
    assert args.name == 'jazzy'
    assert not args.verbose
