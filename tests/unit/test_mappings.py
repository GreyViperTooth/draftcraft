from draftcraft import mappings


def test_plugs_mapping_loads():
    assert mappings.plugs_for("python", "flask") == ["network-bind"]
    assert mappings.plugs_for("node", "express") == ["network-bind"]
    assert mappings.plugs_for("rust", "reqwest") == ["network"]


def test_stage_packages_mapping_loads():
    assert mappings.stage_packages_for("python", "psycopg2") == ["libpq5"]


def test_build_packages_mapping_loads():
    assert mappings.build_packages_for("python", "psycopg2") == ["libpq-dev"]
    assert mappings.build_packages_for("rust", "openssl") == ["libssl-dev", "pkg-config"]


def test_ecosystems_are_namespaced():
    # 'redis' means a different dependency in python and rust, and nothing in go.
    assert mappings.plugs_for("python", "redis") == ["network"]
    assert mappings.plugs_for("go", "redis") == []


def test_unknown_dependency_maps_to_nothing():
    assert mappings.plugs_for("python", "left-pad") == []
    assert mappings.stage_packages_for("node", "left-pad") == []
    assert mappings.build_packages_for("rust", "left-pad") == []


def test_all_mapping_values_are_string_lists():
    for filename in ("plugs.yaml", "stage-packages.yaml", "build-packages.yaml"):
        mapping = mappings.load_mapping(filename)
        assert mapping, f"{filename} should not be empty"
        for ecosystem, entries in mapping.items():
            assert isinstance(ecosystem, str)
            for dep, values in entries.items():
                assert isinstance(dep, str)
                assert all(isinstance(value, str) for value in values)
