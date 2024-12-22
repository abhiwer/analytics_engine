#include <Python.h>
#include <stdio.h>

static PyObject* get_currencies(PyObject* self, PyObject* args) {
    const char* filename = "currency_list/us.csv";
    FILE* file = fopen(filename, "r");
    if (!file) {
        return PyErr_Format(PyExc_FileNotFoundError, "Could not open file %s", filename);
    }

    PyObject* currencies = PyList_New(0);
    char line[256];
    while (fgets(line, sizeof(line), file)) {
        // Remove newline character
        line[strcspn(line, "\n")] = 0;
        PyObject* currency = PyUnicode_FromString(line);
        PyList_Append(currencies, currency);
        Py_DECREF(currency);
    }
    fclose(file);
    return currencies;
}

static PyMethodDef UtilsMethods[] = {
    {"get_currencies", get_currencies, METH_VARARGS, "Get currencies from us.csv"},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef utilsmodule = {
    PyModuleDef_HEAD_INIT,
    "utils",
    NULL,
    -1,
    UtilsMethods
};

PyMODINIT_FUNC PyInit_utils(void) {
    return PyModule_Create(&utilsmodule);
}
