#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# === This file is part of Calamares - <https://calamares.io> ===
#
#   SPDX-FileCopyrightText: 2014-2015 Philip Müller <philm@manjaro.org>
#   SPDX-FileCopyrightText: 2014 Teo Mrnjavac <teo@kde.org>
#   SPDX-FileCopyrightText: 2017 Alf Gaida <agaid@siduction.org>
#   SPDX-FileCopyrightText: 2019 Adriaan de Groot <groot@kde.org>
#   SPDX-FileCopyrightText: 2020 Collabora Ltd
#   SPDX-License-Identifier: GPL-3.0-or-later
#
#   Calamares is Free Software: see the License-Identifier above.
#

import libcalamares
from libcalamares.utils import target_env_call


import gettext
_ = gettext.translation("calamares-python",
                        localedir=libcalamares.utils.gettext_path(),
                        languages=libcalamares.utils.gettext_languages(),
                        fallback=True).gettext


def pretty_name():
    return _("Creating initramfs with dracut.")


def chroot_target_env_call(command):
    chroot = []
    if "chrootDirectory" in libcalamares.job.configuration:
        chroot = [ "arch-chroot", libcalamares.job.configuration["chrootDirectory"] ]

    return target_env_call(chroot + command)


def run_dracut():
    """
    Creates initramfs, even when initramfs already exists.

    :return:
    """
    if "dracutUpdate" in libcalamares.job.configuration:
        return chroot_target_env_call([libcalamares.job.configuration["dracutUpdate"]])
    return chroot_target_env_call(['dracut', '-f'])


def run():
    """
    Starts routine to create initramfs. It passes back the exit code
    if it fails.

    :return:
    """
    return_code = run_dracut()

    if return_code != 0:
        return ( _("Failed to run dracut on the target"),
                 _("The exit code was {}").format(return_code) )
