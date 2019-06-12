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
import subprocess

import gettext
_ = gettext.translation("calamares-python",
                        localedir=libcalamares.utils.gettext_path(),
                        languages=libcalamares.utils.gettext_languages(),
                        fallback=True).gettext

def pretty_name():
    return _("Tuning home filesystem.")

def run():
    label = ""
    partitions = libcalamares.globalstorage.value("partitions")

    for part in partitions:
        if part["mountPoint"] == "/home":
            ret = subprocess.run(["mkfs." + part["fs"], "-F", "-L", "home", "-O",
                                  "casefold", part["device"]])
            if ret.returncode != 0:
                subprocess.run(["mkfs." + part["fs"], "-F", "-L", "home", "-O",
                                "fname_encoding", part["device"]])
            ret = subprocess.run(["blkid", "-s", "UUID", "-o", "value", part["device"]],
                                 capture_output=True, text=True)
            if ret.returncode == 0:
                libcalamares.utils.debug("Setting {} UUID to {}".format(part["device"],
                        ret.stdout.rstrip()))
                partitions[partitions.index(part)]["uuid"] = ret.stdout.rstrip()
                libcalamares.globalstorage.remove("partitions")
                libcalamares.globalstorage.insert("partitions", partitions)

            break

    return None
