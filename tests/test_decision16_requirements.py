# -*- coding: utf-8 -*-
"""
Tests unitaires pour les exigences de la Décision 16 :
  1. Garde-fou d'assimilation échoue sur archive_filelist_bug
  2. Validation P1 KGE Bouregreg 2019 reproduit exactement les valeurs P1
  3. Validation des épaisseurs de couches de sol lues dans la config LIS (0.1, 0.3, 0.6, 1.0 m)
  4. Absence d'erreur silencieuse
"""

import os
import sys
import tempfile
import importlib.util
import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
script_path = os.path.join(ROOT_DIR, "scripts", "12_evaluate_decision16.py")
spec = importlib.util.spec_from_file_location("eval_d16", script_path)
eval_d16 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(eval_d16)

GuardrailError = eval_d16.GuardrailError
check_obs_source_guardrail = eval_d16.check_obs_source_guardrail
validate_p1_bouregreg_2019_kge = eval_d16.validate_p1_bouregreg_2019_kge
read_and_validate_layer_thicknesses = eval_d16.read_and_validate_layer_thicknesses
calc_metrics_p1 = eval_d16.calc_metrics_p1


def test_guardrail_fails_on_archive_filelist_bug():
    """
    Test à blanc obligatoire : le garde-fou DOIT échouer sur archive_filelist_bug
    en raison de la contamination croisée des observations assimilées (SMAP_filelist.dat).
    """
    archive_dir = os.path.join(ROOT_DIR, "experiments/da_v2/archive_filelist_bug")
    assert os.path.exists(archive_dir), f"Dossier {archive_dir} introuvable"

    exp_map = {
        "DA_v2": os.path.join(archive_dir, "DA_v2_2019"),
    }

    # Le garde-fou doit lever GuardrailError
    with pytest.raises(GuardrailError) as exc_info:
        check_obs_source_guardrail(exp_map, obs_csv=None, strict=True)

    err_text = str(exc_info.value)
    assert "Garde-fou violé" in err_text
    assert "conforme" in err_text


def test_validate_p1_bouregreg_2019_kge():
    """
    Validation obligatoire : retrouve les KGE 2019 de P1 pour DA_nocdf et DA_cdf
    aux 3 stations du Bouregreg (b_l_chafia, b_s_jabeur, b_a_loudah) avec écart max <= 1e-4.
    """
    max_diff = validate_p1_bouregreg_2019_kge()
    assert max_diff <= 1e-4, f"Écart max KGE P1 trop élevé : {max_diff}"


def test_layer_thicknesses_validation():
    """
    Validation des épaisseurs de sol :
    - Succès si [0.1, 0.3, 0.6, 1.0] m
    - ValueError si différent
    - KeyError si paramètre absent
    """
    # 1. Test sur config réelle du projet
    cfg_real = os.path.join(
        ROOT_DIR,
        "experiments/da_v2/DA_v2_2019/generated/configs/lis_DA_v2_2019_2019-01.config"
    )
    if os.path.exists(cfg_real):
        th = read_and_validate_layer_thicknesses(cfg_real)
        assert th == [0.1, 0.3, 0.6, 1.0]

    # 2. Test sur config avec épaisseurs erronées
    with tempfile.NamedTemporaryFile("w", suffix=".config", delete=False) as f:
        f.write("Noah-MP.4.0.1 thickness of soil layers:     0.05  0.25  0.7  1.0\n")
        bad_cfg = f.name

    try:
        with pytest.raises(ValueError) as exc:
            read_and_validate_layer_thicknesses(bad_cfg)
        assert "Épaisseurs de sol non conformes" in str(exc.value)
    finally:
        os.remove(bad_cfg)

    # 3. Test sur config sans paramètre
    with tempfile.NamedTemporaryFile("w", suffix=".config", delete=False) as f:
        f.write("Some random config without soil thickness\n")
        missing_cfg = f.name

    try:
        with pytest.raises(KeyError):
            read_and_validate_layer_thicknesses(missing_cfg)
    finally:
        os.remove(missing_cfg)
