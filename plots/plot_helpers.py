"""Plotting helpers for the Azibo pike population simulations.

Same interface as the helpers of the original Problem Set 4 (6.0002):
``make_one_curve_plot`` for the baseline population (Problem 2) and
``make_two_curve_plot`` for the total and shy populations (Problem 6).

By default each function opens a window with ``plt.show()``. Pass
``filename`` to save the figure instead (for example, for the report).
"""

import matplotlib.pyplot as plt


def _finish_plot(x_label, y_label, title, filename=None, legend=False):
    """Apply labels and title, then show the figure or save it to a file."""
    plt.xlabel(x_label)
    plt.ylabel(y_label)
    plt.title(title)
    if legend:
        plt.legend()
    plt.tight_layout()
    if filename:
        plt.savefig(filename, dpi=150)
        plt.close()
    else:
        plt.show()


def make_one_curve_plot(x_coords, y_coords, x_label, y_label, title, filename=None):
    """Plot one curve, such as the mean population across trials.

    Args:
        x_coords: x values (for example, ``range(num_steps)``).
        y_coords: y values, the same length as ``x_coords``.
        x_label, y_label: axis labels.
        title: plot title.
        filename: optional path; if given, the figure is saved there instead
            of being shown.
    """
    plt.figure()
    plt.plot(x_coords, y_coords)
    _finish_plot(x_label, y_label, title, filename)


def make_two_curve_plot(x_coords, y_coords1, y_coords2, y_name1, y_name2,
                        x_label, y_label, title, filename=None):
    """Plot two curves on the same axes, with a legend.

    Args:
        x_coords: x values shared by both curves.
        y_coords1, y_coords2: y values of each curve.
        y_name1, y_name2: legend labels of each curve.
        x_label, y_label: axis labels.
        title: plot title.
        filename: optional path; if given, the figure is saved there instead
            of being shown.
    """
    plt.figure()
    plt.plot(x_coords, y_coords1, label=y_name1)
    plt.plot(x_coords, y_coords2, label=y_name2)
    _finish_plot(x_label, y_label, title, filename, legend=True)
