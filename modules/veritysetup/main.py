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

import subprocess


import libcalamares
from libcalamares.utils import check_target_env_call


import gettext
_ = gettext.translation("calamares-python",
                        localedir=libcalamares.utils.gettext_path(),
                        languages=libcalamares.utils.gettext_languages(),
                        fallback=True).gettext


def get_device_by_label(label):
    for entry in libcalamares.globalstorage.value("partitions"):
        print(entry)
        if entry["name"] == label:
            return entry["device"]

    return None


def get_device_by_uuid(uuid):
    for entry in libcalamares.globalstorage.value("partitions"):
        print(entry)
        if entry["uuid"] == uuid:
            return entry["device"]

    return None


def get_device_by_partlabel(partlabel):
    for entry in libcalamares.globalstorage.value("partitions"):
        print(entry)
        if entry["partlabel"] == partlabel:
            return entry["device"]

    return None


def get_device_by_partuuid(partuuid):
    for entry in libcalamares.globalstorage.value("partitions"):
        print(entry)
        if entry["partuuid"] == partuuid:
            return entry["device"]

    return None


def get_device(device):
    if device.startswith("LABEL="):
        return get_device_by_label(device.replace("LABEL=", ""))
    elif device.startswith("UUID="):
        return get_device_by_uuid(device.replace("UUID=", ""))
    elif device.startswith("PARTLABEL="):
        return get_device_by_partlabel(device.replace("PARTLABEL=", ""))
    elif device.startswith("PARTUUID="):
        return get_device_by_partuuid(device.replace("PARTUUID=", ""))
    else:
        return device


def pretty_name():
    return _("Setup Verity.")


def run():
    """
    Calculates and permanently stores hash verification data for the data
    device to the hash device or file.

    :return:
    """

    data_dev = libcalamares.job.configuration["data"]
    if data_dev == "":
        libcalamares.utils.warning("data is empty")
        return (_("Configuration Error"),
                _("No <pre>data</pre> device is defined."))

    hash_dev = libcalamares.job.configuration["hash"]
    if hash_dev == "":
        libcalamares.utils.warning("hash is empty")
        return (_("Configuration Error"),
                _("No <pre>hash</pre> device is defined."))

    device = get_device(data_dev)
    if not device:
        return (_("Configuration Error"),
                _("No <pre>={}</pre> device not found.").format(data_dev))
    data_dev = device

    device = get_device(hash_dev)
    if device:
        hash_dev = device

    roothash = None
    verity_setup = subprocess.check_output(["veritysetup", "format", data_dev, hash_dev], text=True)
    for line in verity_setup.split('\n'):
        if not line:
            continue
        words = line.split()
        if len(words) == 3 and ' '.join(words[0:2]) == "Root hash:":
            roothash = words[2]
            break

    if roothash:
        libcalamares.globalstorage.insert("roothash", roothash)

    return None
