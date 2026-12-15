from __future__ import annotations

from collections.abc import Sequence

import pytest

from xdist.remote import Producer
from xdist.workermanage import WorkerController

from .loadscope import LoadScopeScheduling


class LoadGroupScheduling(LoadScopeScheduling):
    """Implement load scheduling across nodes, but grouping test by xdist_group mark.

    This class behaves very much like LoadScopeScheduling, but it groups tests by xdist_group mark
    instead of the module or class to which they belong to.
    """

    def __init__(self, config: pytest.Config, log: Producer | None = None) -> None:
        super().__init__(config, log)
        self._group_names: dict[WorkerController, list[str | None]] = {}
        if log is None:
            self.log = Producer("loadgroupsched")
        else:
            self.log = log.loadgroupsched

    def add_node_collection(
        self,
        node: WorkerController,
        collection: Sequence[str],
        group_names: Sequence[str | None] | None = None,
    ) -> None:
        if group_names is not None:
            assert len(collection) == len(group_names)
            self._group_names[node] = list(group_names)
        super().add_node_collection(node, collection)

    def _scope_for_item(self, node: WorkerController, item_index: int) -> str:
        """Determine the scheduling scope for a collected item on a node.

        There are usually 3 cases for a nodeid::

            example/loadsuite/test/test_beta.py::test_beta0
            example/loadsuite/test/test_delta.py::Delta1::test_delta0
            example/loadsuite/epsilon/__init__.py::epsilon.epsilon

        #. Function in a test module.
        #. Method of a class in a test module.
        #. Doctest in a function in a package.

        Tests with the same ``xdist_group`` name share a work unit::

            example/loadsuite/test/test_gamma.py::test_beta0  (group "gname")
            example/loadsuite/test/test_delta.py::Gamma1::test_gamma0  (group "gname")

        Tests are grouped by their ``xdist_group`` name, which workers send
        separately from the collection nodeids. In the above example, scopes
        will be::

            example/loadsuite/test/test_gamma.py::test_beta0
            example/loadsuite/test/test_delta.py::Gamma1::test_gamma0
            gname
            gname
        """
        group_names = self._group_names.get(node)
        if group_names is not None:
            group_name = group_names[item_index]
            if group_name is not None:
                return group_name
        return self.registered_collections[node][item_index]
