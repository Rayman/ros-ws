#!/usr/bin/env bash
_WS_DIR=$(ws locate 2> /dev/null)

# if ws doesn't exist, don't do anything
test "$?" -ne 0 && return 0

source "$_WS_DIR/install/setup.bash"
export ROS_ETC_DIR=/etc/ros
export ROS_HOME=$_WS_DIR/home
