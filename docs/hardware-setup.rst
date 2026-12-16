Hardware setup
--------------

Mariner runs on a small computer, usually a Raspberry Pi, that sits next to or
inside the printer and is wired to the printer's ChiTu mainboard. This page
explains what goes where. You do not need to solder anything if your Pi
already has header pins, but you will be opening the printer and connecting
wires to its mainboard, so take your time and double check each connection
before powering anything on.

.. warning::
   Turn the printer off and unplug it from the wall before opening it, and
   keep it unplugged while you work on the wiring.


How the Pi connects to the printer
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

There are two connections between the Pi and the mainboard, and each does a
different job:

.. list-table::
   :header-rows: 1
   :widths: 20 40 40

   * - Connection
     - What it is for
     - If it is missing or wrong
   * - **Serial** (three wires from the Pi's GPIO header to the mainboard's
       serial header)
     - Mariner sends commands over it (start, pause, resume and stop a
       print) and reads the print status.
     - The web interface shows the printer as offline, and
       :ref:`GET /api/print_status` reports ``CLOSED``.
   * - **USB** (a cable from the Pi's USB OTG port to the mainboard's USB
       port)
     - The Pi pretends to be a USB drive. The printer reads the files you
       upload to Mariner from it, exactly as it would from a USB stick.
     - The printer does not see your files, or shows an error such as
       ``Disk init fail`` (see :ref:`Troubleshooting`).

The Pi also needs power, which can come from its own power supply or from the
printer (see :ref:`Powering the Pi`).

You will need the parts listed in :ref:`Raspberry Pi Setup`: one of the
supported Pi models, the USB cable that matches it, a power supply, and a
micro-SD card. You will also need three jumper wires for the serial
connection; the connector they need on the mainboard end depends on your
board.

.. note::
   The Pi Zero W comes without header pins, so you would have to solder them
   on to use the serial pins. The Pi Zero WH is the same board with the pins
   already soldered.


Preparing the Pi
~~~~~~~~~~~~~~~~

Before you wire anything, install Raspberry Pi OS on the micro-SD card and
make sure you can reach the Pi over WiFi with SSH. `Raspberry Pi Imager
<https://www.raspberrypi.com/software/>`_ can set the WiFi network, the user
and SSH access while it writes the card. Once the Pi is inside the printer it
is much harder to plug in a screen and keyboard, so check that you can log in
over SSH first.


Serial wiring
~~~~~~~~~~~~~

The serial connection uses three pins on the Pi's 40-pin GPIO header. They are
in the same place on every supported model:

.. list-table::
   :header-rows: 1
   :widths: 15 25 60

   * - Pi pin
     - Pi function
     - Connect to, on the mainboard's serial header
   * - 8
     - GPIO14 (TXD, transmit)
     - **RX** (receive)
   * - 10
     - GPIO15 (RXD, receive)
     - **TX** (transmit)
   * - 6
     - Ground
     - **GND**

Pin 1 is at the end of the header nearest the micro-SD card slot, on the row
away from the edge of the board. Odd-numbered pins are on that row and
even-numbered pins on the row along the edge, so pin 2, a 5 V pin, is next to
pin 1. Check against the official
`GPIO pinout <https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#gpio>`_
before you connect anything.

A few things to get right:

* **Cross TX and RX.** The Pi's transmit pin goes to the mainboard's receive
  pin and the other way around. Connecting TX to TX and RX to RX is an easy
  mistake to make, and the symptom is a printer that shows as offline.
* **Always connect ground.** Serial does not work reliably without a common
  ground between the two boards.
* **Leave the 5 V pin of the mainboard's serial header unconnected,** unless
  you decide to power the Pi from the mainboard (see :ref:`Powering the Pi`).
  If you do, connect it only to one of the Pi's 5 V pins (2 or 4). The Pi's
  GPIO pins work at 3.3 V and are not 5 V tolerant: never connect 5 V to pin 8
  or 10.

Mariner talks to the printer on ``/dev/serial0``, the Pi's UART on pins 8 and
10, at 115200 baud. The software side of this is covered in
:ref:`Setting up the serial port`, and both values can be changed in the
``[printer]`` section of ``config.toml``.


USB connection
~~~~~~~~~~~~~~

The USB cable goes from the Pi's USB OTG port to the USB port of the
mainboard, the one you would otherwise plug a USB stick into. Which port on
the Pi to use depends on the model:

.. list-table::
   :header-rows: 1
   :widths: 20 40 40

   * - Pi model
     - Port to use
     - Cable
   * - Pi Zero W / WH
     - The micro-USB port marked **USB**, not the one marked **PWR**.
     - Micro-USB to USB-A male
   * - Pi 3A+
     - The USB-A port. The software setup puts it in device mode with
       ``dtoverlay=dwc2,dr_mode=peripheral``.
     - USB-A male to USB-A male
   * - Pi 4B
     - The USB-C port, which is also its power input.
     - USB-C to USB-A male

The cable must carry data. Many cheap USB cables only carry power, and with
one of those the printer never sees the Pi (see *Disk init fail* under
:ref:`Troubleshooting`).

**Do not connect the cable's 5 V line.** Both the Pi and the mainboard have
their own power, and the 5 V line would connect the two supplies together. A
common way to avoid it is to put a small piece of tape over the 5 V contact of
the USB-A plug that goes into the mainboard, so that only the data and ground
contacts touch.

.. note::
   On the Pi 4B the USB-C port is both the only port that can act as a USB
   device and the power input. With the cable's 5 V line isolated, the Pi has
   to be powered another way, such as through the 5 V pins of its GPIO
   header.


Powering the Pi
~~~~~~~~~~~~~~~

The Pi needs a steady 5 V supply. There are three ways to power it, in order
of preference:

1. **Its own USB power supply,** plugged into the Pi's power port (the
   micro-USB port marked **PWR** on a Pi Zero W, the micro-USB port on a Pi
   3A+). This is the simplest option and the one to try first if you run into
   problems.
2. **A step-down (buck) converter from the printer's power supply,** wired to
   the Pi's 5 V and ground pins, so that the Pi turns on and off with the
   printer. Check what voltage your printer's power supply gives, and use a
   converter rated for it that outputs 5 V with enough current for your Pi
   model.
3. **The 5 V pin of the mainboard's serial header.** This has been reported
   to work with a Pi Zero W; other models probably will not work. Users
   powering the Pi this way have also seen weaker WiFi, slow uploads and
   serial connection drops (see *Slow WiFi* under :ref:`Troubleshooting`).

Use only one of these at a time.


Placing the Pi
~~~~~~~~~~~~~~

Printer cases are often metal, which weakens WiFi. If uploads are slow, try
moving the Pi outside the case, adding an external antenna, or using a model
with Ethernet. *Slow WiFi* under :ref:`Troubleshooting` has more
suggestions.


Checking the hardware
~~~~~~~~~~~~~~~~~~~~~

You can only check the wiring once the software is installed, so carry on with
the :doc:`software setup <software-setup>`. When it is done:

* If the web interface shows the printer as offline, Mariner cannot talk to it
  over serial. Check that TX and RX are crossed, that ground is connected, and
  the :ref:`serial port setup <Setting up the serial port>`.
* If the printer does not list the files you upload, or reports ``Disk init
  fail``, the USB connection is the problem. Check that the cable carries data,
  that it is in the Pi's OTG port, and the :ref:`USB Gadget Setup`.

:ref:`Troubleshooting` covers these and other common problems.


Other computers
~~~~~~~~~~~~~~~

Mariner is not tied to the Raspberry Pi. Any Linux computer works if it has:

* a USB port that can act as a USB device (USB OTG), for the USB connection.
  ``mariner3d-setup-pi`` also supports Armbian boards (see
  :ref:`Automated setup`), and
* a serial port for the serial connection. This can be a USB to serial adapter
  set to 3.3 V, the same level as the Pi's pins. Set ``serial_port`` in the
  ``[printer]`` section of ``config.toml`` to its device, for example
  ``/dev/ttyUSB0``.


Printer-specific notes
~~~~~~~~~~~~~~~~~~~~~~

The wiring is the same for every ChiTu-based printer. What changes is where
the serial header and USB port are on the mainboard and how to get to them.
See :ref:`Supported Printers` for the printers Mariner has been tested with.

For a step-by-step walkthrough with photos on an Elegoo Mars Pro, see `this
blog post <https://l9o.dev/posts/controlling-an-elegoo-mars-pro-remotely/>`_.
The setup for other printers is almost identical.

Once your hardware is set up, it's time to :doc:`set up the software
<software-setup>`.
