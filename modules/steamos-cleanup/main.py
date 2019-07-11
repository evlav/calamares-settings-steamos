#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# === This file is part of Calamares - <https://github.com/calamares> ===
#
#   Copyright 2019, Collabora Ltd <arnaud.ferraris@collabora.com>
#
#   Calamares is free software: you can redistribute it and/or modify
#   it under the terms of the GNU General Public License as published by
#   the Free Software Foundation, either version 3 of the License, or
#   (at your option) any later version.
#
#   Calamares is distributed in the hope that it will be useful,
#   but WITHOUT ANY WARRANTY; without even the implied warranty of
#   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
#   GNU General Public License for more details.
#
#   You should have received a copy of the GNU General Public License
#   along with Calamares. If not, see <http://www.gnu.org/licenses/>.

import libcalamares
import os

import gettext
_ = gettext.translation("calamares-python",
                        localedir=libcalamares.utils.gettext_path(),
                        languages=libcalamares.utils.gettext_languages(),
                        fallback=True).gettext

def pretty_name():
    return _("Cleaning up.")

def run():
    root_mount_point = libcalamares.globalstorage.value("rootMountPoint")
    target_etc_dir = root_mount_point + "/etc/"

    # Check whether we are using an atomic image and update the /etc location accordingly
    cmdline = open("/proc/cmdline", "r")
    cmdargs = cmdline.read().split(" ")
    for line in cmdargs:
        if "roothash" in line:
            target_etc_dir = root_mount_point + "/var/local/etc-overlay/upper/"
            break

    # Clear the machine-id file on the installed system
    machine_id = open(target_etc_dir + "machine-id", "w")
    machine_id.close()

    # Remove SSH host keys on the installed system
    target_ssh_dir = target_etc_dir + "ssh/"
    for file in os.listdir(target_ssh_dir):
        if file.startswith("ssh_host") and "key" in file:
            os.remove(target_ssh_dir + file)

    return None
