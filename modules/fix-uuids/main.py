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
import subprocess
import re

import gettext
_ = gettext.translation("calamares-python",
                        localedir=libcalamares.utils.gettext_path(),
                        languages=libcalamares.utils.gettext_languages(),
                        fallback=True).gettext

PART_TYPES = {
    "esp":    "c12a7328-f81f-11d2-ba4b-00a0c93ec93b",
    "efi":    "ebd0a0a2-b9e5-4433-87c0-68b6b72699c7",
    "verity": "2c7357ed-ebd2-46d9-aec1-23d437ec2bf5",
    "rootfs": "4f68bce3-e8cd-4db1-96e7-fbcaf984b709",
    "var":    "0fc63daf-8483-4772-8e79-3d69d8477de4",
    "home":   "933ac7e1-2eb4-4f13-b844-0e14e2aef915"
}

def pretty_name():
    return _("Setting partitions attributes.")

def get_partition_type(label):
    for type in PART_TYPES:
        if type in label:
            return type

    return None

def get_device_and_partition(device):
    basedevice = ""
    partnum = ""
    partition = os.path.basename(device)
    tmp = partition
    identify_number = True
    while len(tmp) > 0:
        if identify_number:
            if tmp[-1:].isnumeric():
                partnum = tmp[-1:] + partnum
                tmp = tmp[:-1]
                continue
            else:
                identify_number = False
        libcalamares.utils.debug("Got number {0} for device {1}".format(partnum, partition))
        libcalamares.utils.debug("Base device is {0}".format(tmp))
        devicepath = os.path.join("/dev", tmp)
        if os.path.exists(devicepath):
            basedevice = devicepath
            break
        tmp = tmp[:-1]

    return basedevice, partnum

def set_partition_attributes(partition, uuid, label, type):
    device, partnum = get_device_and_partition(partition)
    subprocess.run(["sfdisk", "--part-uuid", device, partnum, uuid])
    subprocess.run(["sfdisk", "--part-label", device, partnum, label])
    if type is not None:
        subprocess.run(["sfdisk", "--part-type", device, partnum, type])

def run():
    partitions = libcalamares.globalstorage.value("partitions")

    for part in partitions:
        if not part["mountPoint"]:
            continue

        if "source" in part:
            ret = subprocess.run(["blkid", "-s", "PARTUUID", "-s", "PARTLABEL", part["source"]],
                    capture_output=True, text=True)
            if ret.returncode == 0:
                # Parse source partition UUID & label
                match = re.search('PARTUUID="([a-fA-F0-9-]*)"', ret.stdout)
                uuid = match.group(1)
                match = re.search('PARTLABEL="([^"]*)"', ret.stdout)
                label = match.group(1)
                # Get partition type based on partition label
                type = get_partition_type(label)
                # Set destination partition attributes
                set_partition_attributes(part["device"], uuid, label, type)

    return None
