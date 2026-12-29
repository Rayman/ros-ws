import importlib
import logging
import os

import pytest
import ros_ws.workspace
import xdg
from ros_ws import autoremove, create, list_workspaces, locate, name, remove, save, switch


@pytest.fixture()
def empty_config_home(tmpdir, monkeypatch):
    """
    Monkeypatch XDG_CONFIG_HOME to an empty directory in /tmp
    """
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmpdir))
    importlib.reload(xdg)
    importlib.reload(ros_ws.workspace)
    return tmpdir


def test_fixture(empty_config_home):
    assert ros_ws.workspace.config_dir.startswith('/tmp')


def test_list(empty_config_home):
    list_workspaces(verbose=True)


@pytest.mark.skip()
def test_ws_create(empty_config_home):
    # TODO: implement when the final implementation of create is finished
    create(verbose=True)


def test_ws_switch(empty_config_home):
    switch('unknown', verbose=True)


def test_ws_save(empty_config_home):
    save('dir', 'name', verbose=True)


def test_ws_list(empty_config_home):
    assert len(empty_config_home.listdir()) == 0

    list_workspaces(verbose=True)

    config = empty_config_home.join('ros-ws')
    assert config.check(dir=1)
    assert config.join('workspace').check(exists=0)
    assert config.join('workspaces').check(dir=1)


def test_ws_locate(empty_config_home):
    locate(verbose=True)
    assert len(empty_config_home.listdir()) == 0


def test_ws_name(empty_config_home):
    name(verbose=True)
    assert len(empty_config_home.listdir()) == 0


def test_remove_active_workspace(empty_config_home):
    workspace = empty_config_home.mkdir('project')
    workspace.join('notes').write('keep me')
    save(str(workspace), 'jazzy', verbose=False)

    assert not remove('jazzy', verbose=False)

    assert not os.path.lexists(ros_ws.workspace.ws_file)
    assert not os.listdir(ros_ws.workspace.ws_dir)
    assert workspace.join('notes').read() == 'keep me'


def test_remove_alias_keeps_active_workspace(empty_config_home):
    workspace = empty_config_home.mkdir('project')
    save(str(workspace), 'jazzy', verbose=False)
    save(str(workspace), 'alias', verbose=False)

    assert not remove('alias', verbose=False)

    assert os.path.samefile(ros_ws.workspace.ws_file, str(workspace))
    assert os.listdir(ros_ws.workspace.ws_dir) == ['jazzy']


def test_remove_missing_workspace(empty_config_home):
    workspace = empty_config_home.mkdir('project')
    save(str(workspace), 'jazzy', verbose=False)
    workspace.remove()

    assert not remove('jazzy', verbose=False)

    assert not os.path.lexists(ros_ws.workspace.ws_file)
    assert not os.listdir(ros_ws.workspace.ws_dir)


def test_remove_rejects_paths_and_regular_files(empty_config_home):
    save(str(empty_config_home.mkdir('project')), 'jazzy', verbose=False)
    regular = empty_config_home.join('ros-ws', 'workspaces', 'file')
    regular.write('keep me')

    for invalid in ('unknown', 'file', '../workspace', ros_ws.workspace.ws_file):
        assert remove(invalid, verbose=False) == 1

    assert os.path.islink(ros_ws.workspace.ws_file)
    assert regular.read() == 'keep me'


def test_autoremove_without_registrations(empty_config_home):
    assert not autoremove(verbose=False)
    assert not empty_config_home.listdir()


def test_autoremove_missing_workspaces(empty_config_home):
    moved = empty_config_home.mkdir('project')
    moved.join('notes').write('keep me')
    save(str(moved), 'first', verbose=False)
    save(str(moved), 'alias', verbose=False)
    save(str(empty_config_home.mkdir('other')), 'other', verbose=False)
    new_path = empty_config_home.join('moved')
    moved.rename(new_path)

    assert not autoremove(verbose=False)
    assert not os.path.lexists(ros_ws.workspace.ws_file)
    assert os.listdir(ros_ws.workspace.ws_dir) == ['other']
    assert new_path.join('notes').read() == 'keep me'
    assert not autoremove(verbose=False)


def test_autoremove_keeps_valid_workspaces(empty_config_home):
    active = empty_config_home.mkdir('active')
    save(str(active), 'current', verbose=False)
    links = empty_config_home.join('ros-ws', 'workspaces')
    os.symlink('missing', str(links.join('stale')))
    os.symlink('current', str(links.join('relative')))

    assert not autoremove(verbose=False)

    assert sorted(os.listdir(str(links))) == ['current', 'relative']
    assert os.path.samefile(ros_ws.workspace.ws_file, str(active))


def test_list_marks_missing_workspaces(empty_config_home, capsys):
    save(str(empty_config_home.mkdir('active')), 'current', verbose=False)
    links = empty_config_home.join('ros-ws', 'workspaces')
    os.symlink('missing', str(links.join('stale')))
    os.symlink('current', str(links.join('relative')))

    list_workspaces(verbose=False)

    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 3
    assert any('relative' in line for line in lines)
    missing = [line for line in lines if 'No such directory' in line]
    assert len(missing) == 1 and 'stale' in missing[0]


def test_autoremove_keeps_unrelated_entries_and_reports_errors(empty_config_home):
    links = empty_config_home.ensure('ros-ws', 'workspaces', dir=True)
    links.join('notes').write('keep me')
    links.mkdir('folder')
    os.symlink('notes', str(links.join('file-link')))
    os.symlink('loop', str(links.join('loop')))
    os.symlink('missing', str(links.join('stale')))

    assert autoremove(verbose=False) == 1
    assert sorted(os.listdir(str(links))) == ['file-link', 'folder', 'loop', 'notes']
    assert links.join('notes').read() == 'keep me'


def test_switch_does_not_log_symlink(empty_config_home, caplog):
    save(str(empty_config_home.mkdir('project')), 'jazzy', verbose=False)
    caplog.set_level(logging.INFO)
    caplog.clear()

    assert not switch('jazzy', verbose=False)

    assert not caplog.records


def test_create_returns_save_error(empty_config_home, monkeypatch):
    monkeypatch.setattr(ros_ws.workspace, 'create_workspace_with_colcon', lambda extend_path, dir: 0)
    monkeypatch.setattr(ros_ws.workspace, 'save', lambda dir, name, verbose: 1)

    assert ros_ws.workspace.create('/opt/ros/jazzy', str(empty_config_home), 'jazzy', verbose=False) == 1
