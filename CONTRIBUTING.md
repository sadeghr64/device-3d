# Contributing to Device-3D

Contributions, bug reports, new parametric geometry helpers, example scenes, and viewer enhancements are welcome!

## Development Setup

1. Fork and clone the repository:
   ```bash
   git clone https://github.com/sadeghr64/device-3d.git
   cd device-3d
   ```
2. Run the regression test suite (Python 3.9+ standard library only):
   ```bash
   python3 -B device-3d/scripts/test_build.py -v
   ```
   *(Optional on Linux/macOS: `pip install pillow` to also exercise the `photo_to_3d.py` image pipeline tests.)*

## Contribution Guidelines

- **Keep `build.py` zero-dependency**: Do not introduce external Python packages into `device-3d/scripts/build.py` or `geom_helpers.py`.
- **Keep HTML outputs 100% offline**: Never add CDN links, external font URLs, or network requests to `assets/viewer.html` or `assets/viewer.js`.
- **Maintain backward compatibility**: Existing `v1` and `v2` JSON scenes must continue validating and building without errors.
- **No proprietary/confidential files**: Do not commit proprietary client drawings, datasheets, or licensed CAD files. Use generic/educational or publicly documented standard dimensions in `examples/`.
- **Add tests**: Include unit tests in `device-3d/scripts/test_build.py` for any new schema feature, geometry primitive, or validator check.
