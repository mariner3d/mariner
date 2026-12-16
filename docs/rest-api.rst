REST API
========

Mariner's web interface talks to the backend through a small JSON API under
``/api/``. You can call the same endpoints from your own scripts, home
automation or other tools to check on a print, manage files and control the
printer.

.. warning::
   This API was built for Mariner's own web interface. It is not versioned and
   it can change between releases without notice, so pin the Mariner version
   your integration was written against and check this page when you upgrade.

.. warning::
   The API has no authentication. Anyone who can reach Mariner's port can
   start, pause and cancel prints, delete files and shut down the host. Only
   run Mariner on a network you trust.

Slicers and other tools that speak a printer protocol have their own
endpoints, which are documented separately:

* **ChiTuBox and other SDCP clients:** see :doc:`sdcp-clients`.
* **UVTools:** see :ref:`UVTools`. The ``/uvtools/`` endpoints do not need a
  CSRF token, so they can be the simplest option for a script that only
  uploads files and starts, pauses or stops prints.


Conventions
-----------

**Base URL.** The examples below assume Mariner is reachable at
``http://raspberrypi.local:5000``; replace it with your Pi's IP address or
hostname. The port is the ``port`` setting under ``[http]`` in
``config.toml``. The ``config.toml`` installed by the packages sets it to
``5000``; with no configuration file at all, Mariner listens on ``5050``.

The examples set the base URL once:

.. code-block:: shell-session

   $ MARINER=http://raspberrypi.local:5000

**Parameters** are passed in the query string, for ``GET`` and ``POST``
requests alike. The only exception is the file sent to
:ref:`POST /api/upload_file`, which goes in a ``multipart/form-data`` body.

**Paths** are relative to the files directory (``files_directory`` in
``config.toml``, ``/mnt/usb_share`` by default) and use ``/`` as separator,
for example ``calibration/bolts.ctb``. ``.`` is the files directory itself. A
path that resolves to somewhere outside the files directory is rejected with
``400 Bad Request``.

**Responses** are JSON, except for :ref:`GET /api/file_preview`, which returns
a PNG image. Endpoints that perform an action answer ``{"success": true}``
when it worked.

**HTTP methods** must match the ones listed for each endpoint. A ``GET`` on an
endpoint that only accepts ``POST`` answers ``404 Not Found``, and a ``POST``
on an endpoint that only accepts ``GET`` answers ``405 Method Not Allowed``.


CSRF tokens
-----------

Mariner enables CSRF protection (`Flask-WTF
<https://flask-wtf.readthedocs.io/en/stable/csrf.html>`_) for the whole
``/api/`` prefix. ``GET`` requests need nothing, but every ``POST`` must send:

* a CSRF token in the ``X-CSRFToken`` header (``X-CSRF-Token`` also works),
  and
* the ``session`` cookie that was issued together with that token.

The token is in a ``<meta name="csrf-token">`` tag of the web page that
Mariner serves at ``/``. The web interface reads it from there and adds the
header to each of its requests; a script can do the same with ``curl`` and a
cookie jar:

.. code-block:: shell-session

   $ TOKEN=$(curl -s -c cookies.txt "$MARINER/" \
       | sed -n 's/.*name="csrf-token" content="\([^"]*\)".*/\1/p')
   $ curl -b cookies.txt -H "X-CSRFToken: $TOKEN" -X POST \
       "$MARINER/api/printer/command/pause_print"
   {
     "success": true
   }

The other ``POST`` examples on this page reuse ``cookies.txt`` and
``$TOKEN`` from this step.

A token is valid for one hour. Mariner also picks a new secret key every time
it starts, which invalidates every token issued before. When a ``POST`` fails
with ``400 Bad Request``, fetch a new token and cookie and try again. The
body of that response is a short HTML page that names the problem:

* ``The CSRF token is missing.``: no ``X-CSRFToken`` header was sent.
* ``The CSRF session token is missing.``: the ``session`` cookie was not sent.
* ``The CSRF token is invalid.``: the token does not match the cookie, or
  Mariner restarted since it was issued.
* ``The CSRF token has expired.``: the token is more than an hour old.


Errors
------

Mariner answers with these status codes when a request fails:

``400 Bad Request``
   A parameter is missing or invalid: the file does not exist, the path is
   outside the files directory, the extension is not supported, and so on.
   Failed CSRF checks also answer ``400`` (see :ref:`CSRF tokens`). The body
   is an HTML page, not JSON.

``404 Not Found``
   No such endpoint, or a ``GET`` on an endpoint that only accepts ``POST``.
   The body is an HTML page.

``500 Internal Server Error`` with a JSON body
   The printer did not answer a command the way Mariner expected, or could
   not be reached over the serial port. The body describes the problem:

   .. code-block:: json

      {
        "title": "Unexpected Printer Response",
        "description": "The printer returned an unexpected response: ''",
        "traceback": "Traceback (most recent call last):\n  ..."
      }

   ``title`` and ``description`` are meant to be shown to people;
   ``traceback`` is the Python traceback, for bug reports.

``500 Internal Server Error`` with a plain-text body
   Any other unexpected failure, for example asking for the details of a file
   Mariner cannot read. Check the ``mariner3d`` logs (see
   :ref:`Troubleshooting`) for the cause.

Check the status code first, and only parse the body as JSON when the
``Content-Type`` is ``application/json``.


Printer status
--------------

GET /api/print_status
~~~~~~~~~~~~~~~~~~~~~

Returns what the printer is doing. The web interface calls it every five
seconds while it is open.

This endpoint takes no parameters, and it does not fail when the printer is
unreachable: if Mariner cannot read the printer over the serial port, it
answers with ``"state": "CLOSED"`` instead.

.. code-block:: shell-session

   $ curl "$MARINER/api/print_status"

While printing:

.. code-block:: json

   {
     "state": "PRINTING",
     "selected_file": "stairs.ctb",
     "progress": 32.25,
     "current_layer": 130,
     "layer_count": 400,
     "print_time_secs": 5621,
     "time_left_secs": 3808
   }

When idle:

.. code-block:: json

   {
     "state": "IDLE",
     "selected_file": "",
     "progress": 0.0
   }

.. list-table::
   :header-rows: 1
   :widths: 20 15 65

   * - Field
     - Type
     - Description
   * - ``state``
     - string
     - One of ``IDLE``, ``STARTING_PRINT``, ``PRINTING``, ``PAUSED`` or
       ``CLOSED``. ``CLOSED`` means Mariner could not talk to the printer:
       it is off, the serial port is not set up, or the wiring is loose.
   * - ``selected_file``
     - string
     - The file the printer reports as selected, as a path relative to the
       files directory. Can be empty.
   * - ``progress``
     - number
     - Percentage of the layers already completed, from ``0`` to ``100``.
       Always ``0`` when idle or closed.
   * - ``current_layer``
     - integer
     - The layer being printed, counting from 1. Only during
       a print.
   * - ``layer_count``
     - integer
     - Total number of layers in the file. Only during a
       print.
   * - ``print_time_secs``
     - integer
     - Estimated time for the whole print, in seconds, as stored in the file
       by the slicer. Only during a print.
   * - ``time_left_secs``
     - integer
     - Estimated time left, in seconds, from ``print_time_secs`` and
       ``progress``. Only during a print.

"During a print" means ``STARTING_PRINT``, ``PRINTING`` or ``PAUSED`` with a
selected file. Outside of a print, those fields are left out of the response,
not set to ``null``.


Files
-----

GET /api/list_files
~~~~~~~~~~~~~~~~~~~

Lists the contents of one directory, without descending into subdirectories.

.. list-table::
   :header-rows: 1
   :widths: 20 15 65

   * - Parameter
     - Required
     - Description
   * - ``path``
     - no
     - Directory to list. Defaults to ``.``, the files directory.

.. code-block:: shell-session

   $ curl "$MARINER/api/list_files?path=."

.. code-block:: json

   {
     "directories": [
       { "dirname": "calibration" }
     ],
     "files": [
       {
         "filename": "notes.txt",
         "path": "notes.txt",
         "can_be_printed": false
       },
       {
         "filename": "stairs.ctb",
         "path": "stairs.ctb",
         "can_be_printed": true,
         "print_time_secs": 5621
       }
     ]
   }

``directories`` and ``files`` are each sorted by modification time, newest
first. Each entry in ``files`` has:

.. list-table::
   :header-rows: 1
   :widths: 20 15 65

   * - Field
     - Type
     - Description
   * - ``filename``
     - string
     - Name of the file.
   * - ``path``
     - string
     - Path relative to the files directory. Pass it as ``filename`` to the
       other file endpoints and to ``start_print``.
   * - ``can_be_printed``
     - boolean
     - ``true`` if the file has a supported extension and Mariner could read
       it. Other files are still listed, with ``false``.
   * - ``print_time_secs``
     - integer
     - Estimated print time in seconds. Only present when ``can_be_printed``
       is ``true``.

**Errors:** ``400`` if ``path`` is outside the files directory; ``500`` if it
does not exist or is not a directory.

GET /api/file_details
~~~~~~~~~~~~~~~~~~~~~

Returns the metadata Mariner reads from a sliced file.

.. list-table::
   :header-rows: 1
   :widths: 20 15 65

   * - Parameter
     - Required
     - Description
   * - ``filename``
     - yes
     - Path of the file, relative to the files directory.

.. code-block:: shell-session

   $ curl "$MARINER/api/file_details?filename=stairs.ctb"

.. code-block:: json

   {
     "filename": "stairs.ctb",
     "path": "stairs.ctb",
     "bed_size_mm": [68.04, 120.96, 150.0],
     "height_mm": 20.0,
     "layer_count": 400,
     "layer_height_mm": 0.05,
     "resolution": [1440, 2560],
     "print_time_secs": 5621
   }

.. list-table::
   :header-rows: 1
   :widths: 20 15 65

   * - Field
     - Type
     - Description
   * - ``filename``
     - string
     - Name of the file, without directories.
   * - ``path``
     - string
     - The ``filename`` parameter, as sent.
   * - ``bed_size_mm``
     - array of 3 numbers
     - Printable volume the file was sliced for: X, Y and Z, in millimetres.
   * - ``height_mm``
     - number
     - Height of the model, in millimetres.
   * - ``layer_count``
     - integer
     - Number of layers.
   * - ``layer_height_mm``
     - number
     - Layer thickness, in millimetres.
   * - ``resolution``
     - array of 2 integers
     - Screen resolution the file was sliced for, X and Y, in pixels.
   * - ``print_time_secs``
     - integer
     - Estimated print time, in seconds.

**Errors:** ``400`` if ``filename`` is missing, outside the files directory or
not a file; ``500`` if Mariner cannot read it (for example, an unsupported
format).

GET /api/file_preview
~~~~~~~~~~~~~~~~~~~~~

Returns the preview image the slicer stored in the file, as a PNG.

.. list-table::
   :header-rows: 1
   :widths: 20 15 65

   * - Parameter
     - Required
     - Description
   * - ``filename``
     - yes
     - Path of the file, relative to the files directory.

.. code-block:: shell-session

   $ curl -o stairs.png "$MARINER/api/file_preview?filename=stairs.ctb"

The response has ``Content-Type: image/png`` and ``Content-Disposition:
attachment; filename=<filename>.png``. Other query parameters are ignored; the
web interface adds one (``v``) so that browsers fetch the image again when a
file is replaced under the same name.

**Errors:** same as :ref:`GET /api/file_details`.

POST /api/upload_file
~~~~~~~~~~~~~~~~~~~~~

Uploads a sliced file. Needs a :ref:`CSRF token <CSRF tokens>`.

.. list-table::
   :header-rows: 1
   :widths: 20 15 65

   * - Parameter
     - Required
     - Description
   * - ``path``
     - no
     - Directory to upload into, which must already exist. Defaults to
       ``.``, the files directory.
   * - ``file``
     - yes
     - The file, as the ``file`` field of a ``multipart/form-data`` body.
       Its name must end in ``.ctb``, ``.cbddlp``, ``.fdg`` or ``.photon``.

.. code-block:: shell-session

   $ curl -b cookies.txt -H "X-CSRFToken: $TOKEN" \
       -F "file=@bolts.ctb" "$MARINER/api/upload_file?path=calibration"
   {
     "success": true
   }

Mariner makes the name safe before saving: spaces become underscores and
characters other than ASCII letters, digits, ``.``, ``_`` and ``-`` are
dropped, so ``my model.ctb`` is stored as ``my_model.ctb``. The response does
not include the stored name; call :ref:`GET /api/list_files` to see it. A file
that already exists under that name is replaced.

**Errors:** ``400`` if ``file`` is missing or has an unsupported extension, or
if ``path`` is outside the files directory or is not an existing directory.

POST /api/delete_file
~~~~~~~~~~~~~~~~~~~~~

Deletes a file. Needs a :ref:`CSRF token <CSRF tokens>`. Directories cannot be
deleted through the API.

.. list-table::
   :header-rows: 1
   :widths: 20 15 65

   * - Parameter
     - Required
     - Description
   * - ``filename``
     - yes
     - Path of the file, relative to the files directory.

.. code-block:: shell-session

   $ curl -b cookies.txt -H "X-CSRFToken: $TOKEN" -X POST \
       "$MARINER/api/delete_file?filename=calibration/bolts.ctb"
   {
     "success": true
   }

**Errors:** ``400`` if ``filename`` is missing, outside the files directory,
or not a file (a directory, or a file that does not exist).

POST /api/create_directory
~~~~~~~~~~~~~~~~~~~~~~~~~~

Creates a directory. Needs a :ref:`CSRF token <CSRF tokens>`.

.. list-table::
   :header-rows: 1
   :widths: 20 15 65

   * - Parameter
     - Required
     - Description
   * - ``path``
     - no
     - Directory to create it in, which must already exist. Defaults to
       ``.``, the files directory.
   * - ``name``
     - yes
     - Name of the new directory. A single name, not a path: it cannot
       contain ``/`` or ``\``.

.. code-block:: shell-session

   $ curl -b cookies.txt -H "X-CSRFToken: $TOKEN" -X POST \
       "$MARINER/api/create_directory?path=.&name=calibration"
   {
     "success": true
   }

The name is made safe the same way as uploaded file names, so ``resin tests``
becomes ``resin_tests``.

**Errors:** ``400`` if ``name`` is missing, empty or contains a separator, if
a file or directory with that name already exists, or if ``path`` is outside
the files directory or is not an existing directory.


Printer control
---------------

POST /api/printer/command/<command>
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Sends a command to the printer. Needs a :ref:`CSRF token <CSRF tokens>`.
``<command>`` is one of:

.. list-table::
   :header-rows: 1
   :widths: 20 80

   * - Command
     - What it does
   * - ``start_print``
     - Starts printing the file given in the ``filename`` parameter, a path
       relative to the files directory (the ``path`` field of
       :ref:`GET /api/list_files`). Always pass ``filename``: Mariner does
       not check it before sending it to the printer.
   * - ``pause_print``
     - Pauses the current print.
   * - ``resume_print``
     - Resumes a paused print.
   * - ``cancel_print``
     - Stops the current print.
   * - ``reboot``
     - Reboots the printer's mainboard. This is not the Pi; for that, see
       :ref:`POST /api/host/reboot`.

.. code-block:: shell-session

   $ curl -b cookies.txt -H "X-CSRFToken: $TOKEN" -X POST \
       "$MARINER/api/printer/command/start_print?filename=calibration/bolts.ctb"
   {
     "success": true
   }

The response comes once the printer has acknowledged the command. Follow the
print with :ref:`GET /api/print_status`.

**Errors:** ``500`` with a JSON body if the printer does not acknowledge the
command or cannot be reached; ``500`` with a plain-text body for a
``<command>`` that is not in the table above.


Host control
------------

These endpoints act on the machine Mariner runs on, usually the Raspberry Pi,
not on the printer.

POST /api/host/shutdown
~~~~~~~~~~~~~~~~~~~~~~~

Shuts the host down by running ``shutdown -h now``. Needs a :ref:`CSRF token
<CSRF tokens>`. Takes no parameters.

.. code-block:: shell-session

   $ curl -b cookies.txt -H "X-CSRFToken: $TOKEN" -X POST \
       "$MARINER/api/host/shutdown"
   {
     "success": true
   }

POST /api/host/reboot
~~~~~~~~~~~~~~~~~~~~~

Reboots the host by running ``reboot``. Needs a :ref:`CSRF token <CSRF
tokens>`. Takes no parameters, and answers like :ref:`POST
/api/host/shutdown`.

Both endpoints start the command and answer ``{"success": true}`` right away,
without waiting for it. The response does not tell you whether the command
was allowed to run: the packaged service runs Mariner as the unprivileged
``mariner`` user, so whether it may shut down or reboot the machine depends on
how the host is set up.
