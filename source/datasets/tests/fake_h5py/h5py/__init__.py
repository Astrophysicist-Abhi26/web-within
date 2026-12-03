"""A stand-in for the part of h5py that viirs_trim.py uses, for tests where h5py cannot be installed (the cloud workspace).

It keeps a tree of groups and numpy arrays and pickles it to the file on close. It checks what the code asks of h5py:
dataset shapes and dtypes, chunk shapes no larger than the data, gzip options, attribute and dataset names. It does not
test HDF5 itself; the self-test in viirs_trim.py does that on the Mac with the real h5py before any download."""
import pickle

import numpy as np

__version__ = 'fake-0'


class version:
    hdf5_version = 'none (fake h5py for tests)'


class _Attrs(dict):
    def __setitem__(self, k, v):
        if isinstance(v, np.ndarray) and v.dtype.kind == 'U':
            raise TypeError('No conversion path for dtype: %r' % v.dtype)      # as h5py: numpy unicode arrays are refused
        if isinstance(v, (list, tuple)) and any(isinstance(x, str) for x in v):
            raise TypeError('No conversion path for dtype: list of str')
        dict.__setitem__(self, k, v)


class Dataset:
    def __init__(self, name, data, chunks=None, compression=None, compression_opts=None, shuffle=False):
        if isinstance(data, str):
            data = np.array(data.encode('utf-8'), dtype=object)                # a scalar string dataset reads back as bytes
        data = np.asarray(data) if not isinstance(data, np.ndarray) else data
        if compression is not None and data.ndim == 0:
            raise TypeError('Scalar datasets don\'t support chunk/filter options')
        if compression is not None and data.size == 0:
            raise ValueError('Chunked format must have non-zero dimensions')
        if chunks not in (None, True):
            if len(chunks) != data.ndim or any(c > max(s, 1) for c, s in zip(chunks, data.shape)):
                raise ValueError('Chunk shape must not be greater than data shape in any dimension. %s is not compatible with %s'
                                 % (chunks, data.shape))
        if compression not in (None, 'gzip', 'lzf'):
            raise ValueError('bad compression %r' % compression)
        if compression == 'gzip' and compression_opts is not None and not 0 <= compression_opts <= 9:
            raise ValueError('GZIP setting must be an integer from 0-9')
        self.name = name
        self._data = data.copy()
        self.attrs = _Attrs()

    shape = property(lambda self: self._data.shape)
    dtype = property(lambda self: self._data.dtype)

    def __getitem__(self, key):
        if self._data.dtype == object and self._data.ndim == 0:
            return self._data.item()
        out = self._data[key]
        return out.copy() if isinstance(out, np.ndarray) else out


class Group:
    def __init__(self, name):
        self.name = name
        self._kids = {}
        self.attrs = _Attrs()

    def _walk(self, path, create=False):
        node = self
        parts = [p for p in path.strip('/').split('/') if p]
        for i, p in enumerate(parts[:-1]):
            if p not in node._kids:
                if not create:
                    raise KeyError(path)
                node._kids[p] = Group(node._path(p))
            node = node._kids[p]
        return node, parts[-1]

    def _path(self, p):
        return (self.name.rstrip('/') + '/' + p) if self.name != '/' else '/' + p

    def create_group(self, path):
        node, last = self._walk(path, create=True)
        if last in node._kids:
            raise ValueError('Unable to create group (name already exists)')
        g = node._kids[last] = Group(node._path(last))
        return g

    def create_dataset(self, path, data=None, **kw):
        node, last = self._walk(path, create=True)
        if last in node._kids:
            raise ValueError('Unable to create dataset (name already exists)')
        d = node._kids[last] = Dataset(node._path(last), data, **kw)
        return d

    def __getitem__(self, path):
        node, last = self._walk(path)
        return node._kids[last]

    def __contains__(self, path):
        try:
            self[path]
            return True
        except KeyError:
            return False

    def __iter__(self):
        return iter(sorted(self._kids))

    def visititems(self, func, _prefix=''):
        for k in sorted(self._kids):
            obj = self._kids[k]
            r = func(_prefix + k, obj)
            if r is not None:
                return r
            if isinstance(obj, Group):
                r = obj.visititems(func, _prefix + k + '/')
                if r is not None:
                    return r


class File(Group):
    def __init__(self, path, mode='r'):
        Group.__init__(self, '/')
        self._fn, self._mode = path, mode
        if mode == 'r':
            with open(path, 'rb') as f:
                tree = pickle.load(f)
            self._kids, self.attrs = tree['kids'], tree['attrs']
        elif mode != 'w':
            raise ValueError(mode)

    def close(self):
        if self._mode == 'w':
            with open(self._fn, 'wb') as f:
                pickle.dump({'kids': self._kids, 'attrs': self.attrs}, f, protocol=4)
            self._mode = 'closed'

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()
