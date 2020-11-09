#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# === This file is part of calamares-settings steamos ===
#
#   SPDX-FileCopyrightText: 2020 Collabora Ltd
#   SPDX-License-Identifier: GPL-3.0-or-later
#
#   calamares-settings steamos is Free Software: see the License-Identifier above.
#

import os
import subprocess


import libcalamares


import gettext
_ = gettext.translation("calamares-python",
                        localedir=libcalamares.utils.gettext_path(),
                        languages=libcalamares.utils.gettext_languages(),
                        fallback=True).gettext


def pretty_name():
    return _("Remounting partitions.")


def run():
    """
    Remount already mounted filesystems in the target with some options.
    Filesystems are automatically mounted from the partitioning module and
    extra filesystems may be mounted from the mount module.

    :return:
    """

    rootMountPoint = libcalamares.globalstorage.value("rootMountPoint")
    for entry in libcalamares.job.configuration["remount"]:
        mountPoint = os.path.join(rootMountPoint, entry["mountPoint"].strip("/"))
        if not os.path.ismount(mountPoint):
            libcalamares.utils.warning("{} is not mounted".format(mountPoint))

        options = ["remount"]
        options += entry["options"].split()
        subprocess.check_output(["mount", "-o", ",".join(options), mountPoint], text=True)

    return None
