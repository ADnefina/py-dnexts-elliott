from dnextsutils.enums import DNextsEnumWaveResult, DNextsEnumWaveType, WAVE_RESULT_TRUNCATED_FIFTH_LABEL

from helpers import make_payload, make_wave


def base_instance(structure_cls, wave_type):
    structure = object.__new__(structure_cls)
    structure.job_payload = make_payload(wave_type=wave_type)
    return structure


class FakeRuleValidator:
    calls = []
    results = []

    def __init__(self, elliott_wave, job_payload):
        self.elliott_wave = elliott_wave
        self.job_payload = job_payload

    def check_rule(self, wave_rule):
        self.calls.append(wave_rule.__class__.__name__)
        if self.results:
            return self.results.pop(0)
        return None, True


class FakeDiagonalGeometryChecker:
    responses = {
        "check_diagonals_within_channel": True,
        "check_channel_lines_converge": True,
        "check_intersection_beyond_pattern": True,
    }

    def __init__(self, elliott_wave):
        self.elliott_wave = elliott_wave

    def check_diagonals_within_channel(self):
        return self.responses["check_diagonals_within_channel"]

    def check_channel_lines_converge(self):
        return self.responses["check_channel_lines_converge"]

    def check_intersection_beyond_pattern(self):
        return self.responses["check_intersection_beyond_pattern"]


class FakeTriangleGeometryChecker:
    response = {
        "is_valid_channel": True,
        "is_all_waves_bcd_within_channel_tolerance": True,
        "is_wave_e_within_bd_channel_tolerance": True,
        "et_is_wave_a_within_ac_channel_tolerance": True,
        "is_valid_ct_et_intersections": True,
        "is_channel_intersection_within_future_limit": True,
    }

    def __init__(self, elliott_wave):
        self.elliott_wave = elliott_wave

    def validate(self):
        return dict(self.response)


def patch_rule_validator(monkeypatch, module_name, results=None):
    FakeRuleValidator.calls = []
    FakeRuleValidator.results = list(results or [])
    monkeypatch.setattr(f"{module_name}.RuleValidator", FakeRuleValidator)
    return FakeRuleValidator


def assert_rule_delegates(monkeypatch, structure_cls, wave_type, module_name, expected_rule_names, instance_factory=None):
    validator = patch_rule_validator(monkeypatch, module_name, [(None, True)] * len(expected_rule_names))
    structure = instance_factory(structure_cls, wave_type) if instance_factory else structure_cls(job_payload=make_payload(wave_type=wave_type))

    err, valid = structure.check_rules(make_wave(wave_type=wave_type))

    assert err is None
    assert valid is True
    assert validator.calls == expected_rule_names


def assert_detect_success(monkeypatch, structure_cls, wave_type, builder_method, builder_kwargs=None, instance_factory=None):
    calls = {}
    wave = make_wave(wave_type=wave_type)
    builder_kwargs = builder_kwargs or {}

    def fake_builder(self, **kwargs):
        calls["builder_kwargs"] = kwargs
        return None, [wave]

    monkeypatch.setattr(structure_cls, builder_method, fake_builder)
    monkeypatch.setattr(structure_cls, "validate_waves", lambda self, waves: (None, set(waves)))
    structure = instance_factory(structure_cls, wave_type) if instance_factory else structure_cls(job_payload=make_payload(wave_type=wave_type))

    err, waves = structure.detect_waves()

    assert err is None
    assert waves == {wave}
    assert calls["builder_kwargs"] == builder_kwargs


def assert_detect_builder_error(monkeypatch, structure_cls, wave_type, builder_method, instance_factory=None):
    monkeypatch.setattr(structure_cls, builder_method, lambda self, **kwargs: ("builder failed", None))
    structure = instance_factory(structure_cls, wave_type) if instance_factory else structure_cls(job_payload=make_payload(wave_type=wave_type))

    err, waves = structure.detect_waves()

    assert "builder failed" in err
    assert waves is None


def assert_detect_validation_empty(monkeypatch, structure_cls, wave_type, builder_method, instance_factory=None):
    monkeypatch.setattr(structure_cls, builder_method, lambda self, **kwargs: (None, [make_wave(wave_type=wave_type)]))
    monkeypatch.setattr(structure_cls, "validate_waves", lambda self, waves: ("validation failed", set()))
    structure = instance_factory(structure_cls, wave_type) if instance_factory else structure_cls(job_payload=make_payload(wave_type=wave_type))

    err, waves = structure.detect_waves()

    assert err == "validation failed"
    assert waves is None


def assert_derived_detect_success(monkeypatch, structure_cls, base_cls, wave_type):
    wave = make_wave(wave_type=wave_type)
    monkeypatch.setattr(base_cls, "detect_waves", lambda self: (None, {wave}))
    monkeypatch.setattr(structure_cls, "validate_waves", lambda self, waves: (None, set(waves)))

    err, waves = structure_cls(job_payload=make_payload(wave_type=wave_type)).detect_waves()

    assert err is None
    assert waves == {wave}


def assert_derived_detect_super_error(monkeypatch, structure_cls, base_cls, wave_type):
    monkeypatch.setattr(base_cls, "detect_waves", lambda self: ("super failed", None))

    err, waves = structure_cls(job_payload=make_payload(wave_type=wave_type)).detect_waves()

    assert "super failed" in err
    assert waves is None


def patch_allowed_child_structure(monkeypatch, module_name, responses):
    calls = []

    def fake_any_allowed_child_structure(elliott_wave, job_payload, allowed_structures):
        calls.append((job_payload.child_label, job_payload.parent_candidate_id, list(allowed_structures)))
        return responses.pop(0) if responses else (None, list(allowed_structures[:1]))

    monkeypatch.setattr(f"{module_name}.StructureUtil.any_allowed_child_structure", fake_any_allowed_child_structure)
    return calls


def make_child_matches(structure_type=DNextsEnumWaveType.IMPULSE, truncated=False):
    child_wave = make_wave(wave_type=structure_type, gross_movements=[3.0, 1.0, 4.0, 1.0, 5.0])
    if truncated:
        child_wave.wave_result = DNextsEnumWaveResult.TRUNCATED_SUCCESSFUL
        child_wave.err = WAVE_RESULT_TRUNCATED_FIFTH_LABEL
    else:
        child_wave.wave_result = DNextsEnumWaveResult.FULL_SUCCESSFUL
        child_wave.err = None
    return [(structure_type, {child_wave})]


def patch_detect_allowed_child_structures(monkeypatch, module_name, responses):
    calls = []

    def fake_detect_allowed_child_structures(elliott_wave, job_payload, allowed_structures):
        calls.append((job_payload.child_label, job_payload.parent_candidate_id, list(allowed_structures)))
        if responses:
            response = responses.pop(0)
            if len(response) == 2:
                err, structure_types = response
                return err, structure_types, []
            return response
        default_structure = allowed_structures[0]
        return None, [default_structure], make_child_matches(default_structure)

    monkeypatch.setattr(f"{module_name}.StructureUtil.detect_allowed_child_structures", fake_detect_allowed_child_structures)
    return calls


def child_wave_set():
    return {make_wave(wave_type=DNextsEnumWaveType.IMPULSE, gross_movements=[3.0, 1.0, 4.0, 1.0, 5.0])}
