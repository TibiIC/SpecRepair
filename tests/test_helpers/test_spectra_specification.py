import unittest
import numpy as np
import pandas as pd
import spot

from spec_repair.enums import Learning
from spec_repair.model.adaptation_learned import Adaptation
from spec_repair.model.gr1_formula import GR1Formula
from spec_repair.components.heuristic_managers.no_filter_heuristic_manager import NoFilterHeuristicManager
from spec_repair.helpers.formatters.spectra_formula_formatter import SpectraFormulaFormatter
from spec_repair.helpers.parsers.spectra_formula_parser import SpectraFormulaParser
from spec_repair.model.spectra_specification import SpectraSpecification
from spec_repair.model.spectra_atom import SpectraAtom
from spec_repair.helpers.formatters.spot_specification_formatter import SpotSpecificationFormatter
from spec_repair.ltl_types import GR1FormulaType, GR1TemporalType, PathSemantics
from spec_repair.util.path_semantics import use_semantics
from spec_repair.helpers.weakness_measurement.weakness_user_friendly import Weakness
from spec_repair.exceptions import NameClashException
from tests.base_test_case import BaseTestCase
from tests.test_common_utility_strings.specs import spec_perf, spec_fixed_perf, spec_fixed_imperf, \
    spec_asm_eq_gar_weaker, spec_asm_stronger_gar_eq


class TestSpectraSpecification(BaseTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.maxDiff = None
        cls.parser = SpectraFormulaParser()
        cls.formatter = SpectraFormulaFormatter()
        cls.spot_formatter_asm = SpotSpecificationFormatter(GR1FormulaType.ASM)
        cls.spot_formatter_gar = SpotSpecificationFormatter(GR1FormulaType.GAR)
        # Some template spec for method testing
        cls.spec = SpectraSpecification.from_file("./test_files/minepump_strong.spectra")

    def test_file_to_specification_records_all_formulas(self):
        spec_file = "./test_files/minepump_strong.spectra"
        spec = SpectraSpecification.from_file(spec_file)
        # get all entries at column "formula" in the DataFrame
        print(spec._formulas_df.columns)
        formulas = spec._formulas_df["formula"]
        expected_formulas: set[str] = {
            GR1Formula.from_str("\thighwater=false&methane=false;", self.parser).to_str(self.formatter),
            GR1Formula.from_str("\tpump=false;", self.parser).to_str(self.formatter),
            GR1Formula.from_str("G(highwater=true->next(pump=true));", self.parser).to_str(self.formatter),
            GR1Formula.from_str("G(methane=true->next(pump=false));", self.parser).to_str(self.formatter),
            GR1Formula.from_str("G(PREV(pump=true)&pump=true->next(highwater=false));", self.parser).to_str(
                self.formatter),
            GR1Formula.from_str("G(highwater=false|methane=false)", self.parser).to_str(self.formatter),
        }
        for formula in formulas:
            self.assertIn(formula.to_str(self.formatter), expected_formulas)

    def test_add_formula_to_specification(self):
        spec_file = "../input-files/case-studies/spectra/case_study_1/arbiter/strong.spectra"
        spec: SpectraSpecification = SpectraSpecification.from_file(spec_file)
        new_formula: GR1Formula = GR1Formula.from_str("GF(a);", self.parser)
        new_formula_name: str = "a_always_eventually"
        spec.add_formula(new_formula, name=new_formula_name, formula_type=GR1FormulaType.ASM)
        # Check if new_formula belongs to any cell in the dataframe column "formulas"
        self.assertTrue((spec._formulas_df['name'] == new_formula_name).any())
        actual_formula_row = spec._formulas_df[spec._formulas_df['name'] == new_formula_name]

        self.assertEqual(actual_formula_row['name'].iloc[0], new_formula_name)
        self.assertEqual(actual_formula_row['formula'].iloc[0].to_str(self.formatter),
                         new_formula.to_str(self.formatter))
        self.assertEqual(actual_formula_row['when'].iloc[0], GR1TemporalType.JUSTICE)
        self.assertEqual(actual_formula_row['type'].iloc[0], GR1FormulaType.ASM)

    def test_remove_formula_from_specification(self):
        spec_file = "../input-files/case-studies/spectra/case_study_1/arbiter/strong.spectra"
        spec: SpectraSpecification = SpectraSpecification.from_file(spec_file)
        formula_name: str = "a_always"
        spec.remove_formula(name=formula_name)
        # Check if new_formula belongs to any cell in the dataframe column "formulas"
        self.assertFalse((spec._formulas_df['name'] == formula_name).any())

    def test_rename_formula_in_specification(self):
        spec_file = "../input-files/case-studies/spectra/case_study_1/arbiter/strong.spectra"
        spec: SpectraSpecification = SpectraSpecification.from_file(spec_file)
        formula_name: str = "a_always"
        new_formula_name: str = "a_always_sucks"
        spec.rename_formula(old_name=formula_name, new_name=new_formula_name)
        # Check if new_formula belongs to any cell in the dataframe column "formulas"
        self.assertFalse((spec._formulas_df['name'] == formula_name).any())
        self.assertTrue((spec._formulas_df['name'] == new_formula_name).any())

    def test_cannot_add_formula_existing_name_to_specification(self):
        spec_file = "../input-files/case-studies/spectra/case_study_1/arbiter/strong.spectra"
        spec: SpectraSpecification = SpectraSpecification.from_file(spec_file)
        new_formula: GR1Formula = GR1Formula.from_str("G(a);", self.parser)
        new_formula_name: str = "a_always"

        with self.assertRaises(NameClashException):
            spec.add_formula(new_formula, name=new_formula_name, formula_type=GR1FormulaType.ASM)

    def _test_merge_specifications(self, spec_file_paths: list[str]):
        """Helper method to test merging multiple specifications."""
        # Load all specifications
        specs: list[SpectraSpecification] = [
            SpectraSpecification.from_file(file_path)
            for file_path in spec_file_paths
        ]

        # Merge specifications sequentially
        spec_merged: SpectraSpecification = specs[0]
        for spec in specs[1:]:
            spec_merged = spec_merged.merge(spec)

        self._validate_merge_is_equivalent(spec_merged, specs)

    def _validate_merge_is_equivalent(self, spec_merged: SpectraSpecification, specs: list[SpectraSpecification]):
        # Build expected formulas by concatenating all specs
        spec_asm_parts: list[str] = []
        spec_gar_parts: list[str] = []

        for spec in specs:
            spec_asm_parts.append(f"({spec.to_formatted_string(self.spot_formatter_asm)})")
            spec_gar_parts.append(f"({spec.to_formatted_string(self.spot_formatter_gar)})")

        expected_spot_asm: str = "&".join(spec_asm_parts)
        expected_spot_gar: str = "&".join(spec_gar_parts)

        # Get merged formulas
        spec_merged_spot_asm: str = spec_merged.to_formatted_string(self.spot_formatter_asm)
        spec_merged_spot_gar: str = spec_merged.to_formatted_string(self.spot_formatter_gar)

        # Assert equivalence
        self.assertTrue(spot.are_equivalent(spot.formula(expected_spot_asm), spot.formula(spec_merged_spot_asm)))
        self.assertTrue(spot.are_equivalent(spot.formula(expected_spot_gar), spot.formula(spec_merged_spot_gar)))

    def test_merge_two_specifications_where_asms_only_differ(self):
        input_specs_dir = "./test_files/maximal_solutions_from_ssh/old"
        spec_names = ["arbiter_0.spectra", "arbiter_1.spectra"]
        self._test_merge_specifications([f"{input_specs_dir}/{spec_names}" for spec_names in spec_names])

    def test_merge_three_specifications_where_asms_only_differ(self):
        input_specs_dir = "./test_files/maximal_solutions_from_ssh/old"
        spec_names = ["arbiter_0.spectra", "arbiter_1.spectra", "arbiter_2.spectra"]
        self._test_merge_specifications([f"{input_specs_dir}/{spec_names}" for spec_names in spec_names])

    def test_merge_four_specifications_where_asms_only_differ(self):
        input_specs_dir = "./test_files/maximal_solutions_from_ssh/old"
        spec_names = ["arbiter_0.spectra", "arbiter_1.spectra", "arbiter_2.spectra", "arbiter_3.spectra"]
        self._test_merge_specifications([f"{input_specs_dir}/{spec_names}" for spec_names in spec_names])

    def test_merge_five_specifications_where_asms_only_differ(self):
        input_specs_dir = "./test_files/maximal_solutions_from_ssh/old"
        spec_names = ["arbiter_0.spectra", "arbiter_1.spectra", "arbiter_2.spectra", "arbiter_3.spectra", "arbiter_4.spectra"]
        self._test_merge_specifications([f"{input_specs_dir}/{spec_names}" for spec_names in spec_names])

    def test_merge_six_specifications_where_asms_only_differ(self):
        input_specs_dir = "./test_files/maximal_solutions_from_ssh/old"
        spec_names = ["arbiter_0.spectra", "arbiter_1.spectra", "arbiter_2.spectra", "arbiter_3.spectra", "arbiter_4.spectra", "arbiter_5.spectra"]
        self._test_merge_specifications([f"{input_specs_dir}/{spec_names}" for spec_names in spec_names])

    def test_merge_two_specifications_where_asms_are_equivalent_but_names_of_asms_differ(self):
        input_specs_dir = "./test_files/maximal_solutions_from_ssh/old"
        spec_0 = SpectraSpecification.from_file(f"{input_specs_dir}/arbiter_0.spectra")
        spec_1 = SpectraSpecification.from_file(f"{input_specs_dir}/arbiter_0.spectra")
        spec_1.rename_formula("a_always", "a_always_1")
        spec_merged = spec_0.merge(spec_1)
        existing_old = spec_merged._formulas_df[spec_merged._formulas_df['name'] == "a_always"]
        self.assertFalse(existing_old.empty)
        existing_new = spec_merged._formulas_df[spec_merged._formulas_df['name'] == "a_always_1"]
        self.assertTrue(existing_new.empty)

    def test_file_to_specification_records_all_atoms(self):
        spec_file = "./test_files/minepump_strong.spectra"
        spec = SpectraSpecification.from_file(spec_file)

        print(spec._atoms)
        expected_atoms_str: set[str] = {
            str(SpectraAtom.from_str("env boolean highwater;")),
            str(SpectraAtom.from_str("env boolean methane;")),
            str(SpectraAtom.from_str("sys boolean pump;")),
        }
        for atom in spec._atoms:
            self.assertIn(str(atom), expected_atoms_str)

    def test_file_to_specification_works_complex_spec(self):
        spec_file = "./test_files/submarine/submarine_boolean_64_92.spectra"
        spec = SpectraSpecification.from_file(spec_file)
        print(spec._atoms)

    def test_file_to_specification_works_weird_edge_case(self):
        spec_file = "./test_files/edge_cases/spec_1655.spectra"
        spec = SpectraSpecification.from_file(spec_file)
        print(spec._atoms)

    def test_integrate_learning_rule(self):
        spec_file = "./test_files/minepump_strong.spectra"
        spec = SpectraSpecification.from_file(spec_file)
        adaptation = Adaptation(
            type='antecedent_exception',
            formula_name='assumption2_1',
            disjunction_index=0,
            atom_temporal_operators=[('current', 'methane=true')]
        )
        spec.integrate(adaptation)

        formulas = spec._formulas_df["formula"]
        expected_formulas: set[str] = {
            GR1Formula.from_str("\thighwater=false&methane=false;", self.parser).to_str(self.formatter),
            GR1Formula.from_str("\tpump=false;", self.parser).to_str(self.formatter),
            GR1Formula.from_str("G(highwater=true->next(pump=true));", self.parser).to_str(self.formatter),
            GR1Formula.from_str("G(methane=true->next(pump=false));", self.parser).to_str(self.formatter),
            GR1Formula.from_str("G(PREV(pump=true)&pump=true->next(highwater=false));", self.parser).to_str(
                self.formatter),
            GR1Formula.from_str("G(methane=false->highwater=false|methane=false)", self.parser).to_str(self.formatter),
        }
        for formula in formulas:
            self.assertIn(formula.to_str(self.formatter), expected_formulas)

    def test_integrate_learning_rule_multiple(self):
        spec_file = "./test_files/minepump_strong.spectra"
        spec = SpectraSpecification.from_file(spec_file)
        adaptation = Adaptation(
            type='antecedent_exception',
            formula_name='assumption2_1',
            disjunction_index=0,
            atom_temporal_operators=[('current', 'methane=true')]
        )
        adaptation_2 = Adaptation(
            type="consequent_exception",
            formula_name="guarantee1_1",
            disjunction_index=None,
            atom_temporal_operators=[("current", "pump=true")]
        )
        adaptation_3 = Adaptation(
            type="consequent_exception",
            formula_name="guarantee2_1",
            disjunction_index=None,
            atom_temporal_operators=[("current", "pump=false")]
        )
        spec.integrate(adaptation)
        spec.integrate(adaptation_2)
        spec.integrate(adaptation_3)

        formulas = spec._formulas_df["formula"]
        expected_formulas: set[str] = {
            GR1Formula.from_str("\thighwater=false&methane=false;", self.parser).to_str(self.formatter),
            GR1Formula.from_str("\tpump=false;", self.parser).to_str(self.formatter),
            GR1Formula.from_str("G(highwater=true->next(pump=true)|pump=true);", self.parser).to_str(self.formatter),
            GR1Formula.from_str("G(methane=true->next(pump=false)|pump=false);", self.parser).to_str(self.formatter),
            GR1Formula.from_str("G(PREV(pump=true)&pump=true->next(highwater=false));", self.parser).to_str(
                self.formatter),
            GR1Formula.from_str("G(methane=false->highwater=false|methane=false)", self.parser).to_str(self.formatter),
        }
        for formula in formulas:
            self.assertIn(formula.to_str(self.formatter), expected_formulas)

    def test_to_str(self):
        spec_file = "./test_files/minepump_strong.spectra"
        spec = SpectraSpecification.from_file(spec_file)
        expected_str = (
            "module Minepump\n"
            "env boolean highwater;\n"
            "env boolean methane;\n"
            "sys boolean pump;\n"
            "assumption -- initial_assumption\n"
            "\t(highwater=false&methane=false);\n"
            "guarantee -- initial_guarantee\n"
            "\tpump=false;\n"
            "guarantee -- guarantee1_1\n"
            "\tG((highwater=true->next(pump=true)));\n"
            "guarantee -- guarantee2_1\n"
            "\tG((methane=true->next(pump=false)));\n"
            "assumption -- assumption1_1\n"
            "\tG(((PREV(pump=true)&pump=true)->next(highwater=false)));\n"
            "assumption -- assumption2_1\n"
            "\tG((highwater=false|methane=false));"
        )
        spec_str = spec.to_str()
        # remove all new lines more than one from spec string
        spec_str = "\n".join(line for line in spec_str.split("\n") if line.strip())

        self.assertEqual(expected_str, spec_str)

    @unittest.skip("pins the text of the rules before the thesis encoding")
    def test_propositionalise_assumption_exception_no_eventually(self):
        line_data = {
            'name': 'a_always',
            'type': GR1FormulaType.ASM,
            'when': GR1TemporalType.INVARIANT,
            'formula': GR1Formula.from_str("G(a=true);", parser=self.parser)
        }

        line = pd.Series(line_data)
        hm = NoFilterHeuristicManager()
        hm.set_disabled("CONSEQUENT_WEAKENING")
        hm.set_disabled("INVARIANT_TO_RESPONSE_WEAKENING")
        out = self.spec._formula_to_asp_str(line, ['a_always'], for_clingo=False, hm=hm)
        expected = """
%assumption -- a_always
%\tG(a=true)

assumption(a_always).

antecedent_holds(a_always,T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tnot antecedent_exception(a_always,0,T,S).

consequent_holds(a_always,T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,a_always,0,0,T,S).

root_consequent_holds(OP,a_always,0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).
"""
        self.assertMultiLineEqual(expected.strip(), out.strip())

    @unittest.skip("pins the text of the rules before the thesis encoding")
    def test_propositionalise_formula_edge_case_1(self):
        line_data = {
            'name': 'guarantee1_1',
            'type': GR1FormulaType.GAR,
            'when': GR1TemporalType.INVARIANT,
            'formula': GR1Formula.from_str("G(r1=true->F(g1=true));", parser=self.parser)
        }

        line = pd.Series(line_data)
        hm = NoFilterHeuristicManager()
        hm.set_enabled("INVARIANT_TO_RESPONSE_WEAKENING")
        out = self.spec._formula_to_asp_str(line, ['guarantee1_1'], for_clingo=True, hm=hm)
        expected = """
%guarantee -- guarantee1_1
%\tG((r1=true->F(g1=true)))

guarantee(guarantee1_1).

antecedent_holds(guarantee1_1,T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_antecedent_holds(current,guarantee1_1,0,T,S).

root_antecedent_holds(OP,guarantee1_1,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(r1,T2,S).

consequent_holds(guarantee1_1,T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(eventually,guarantee1_1,0,0,T,S).

root_consequent_holds(OP,guarantee1_1,0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\troot_consequent_holds(current,guarantee1_1,1,0,T2,S).

root_consequent_holds(OP,guarantee1_1,1,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(g1,T2,S).
"""
        self.assertMultiLineEqual(expected.strip(), out.strip())

    @unittest.skip("pins the text of the rules before the thesis encoding")
    def test_propositionalise_formula_edge_case_2(self):
        line_data = {
            'name': 'guarantee3_1',
            'type': GR1FormulaType.GAR,
            'when': GR1TemporalType.INVARIANT,
            'formula': GR1Formula.from_str("G(a=false->g1=false&g2=false);", parser=self.parser)
        }

        line = pd.Series(line_data)
        hm = NoFilterHeuristicManager()
        hm.set_disabled("CONSEQUENT_WEAKENING")
        hm.set_enabled("INVARIANT_TO_RESPONSE_WEAKENING")
        out = self.spec._formula_to_asp_str(line, ['guarantee3_1'], for_clingo=True, hm=hm)
        expected = """
%guarantee -- guarantee3_1
%	G((a=false->(g1=false&g2=false)))

guarantee(guarantee3_1).

antecedent_holds(guarantee3_1,T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_antecedent_holds(current,guarantee3_1,0,T,S).

root_antecedent_holds(OP,guarantee3_1,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tnot_holds_at(a,T2,S).

consequent_holds(guarantee3_1,T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,guarantee3_1,0,0,T,S).

root_consequent_holds(OP,guarantee3_1,0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tnot_holds_at(g1,T2,S),
\tnot_holds_at(g2,T2,S).
"""
        self.assertMultiLineEqual(expected.strip(), out.strip())

    @unittest.skip("pins the text of the rules before the thesis encoding")
    def test_propositionalise_formula_edge_case_3(self):
        line_data = {
            'name': 'guarantee4',
            'type': GR1FormulaType.GAR,
            'when': GR1TemporalType.INVARIANT,
            'formula': GR1Formula.from_str("G(g1=false|g2=false);", parser=self.parser)
        }

        line = pd.Series(line_data)
        hm = NoFilterHeuristicManager()
        hm.set_disabled("ANTECEDENT_WEAKENING")
        hm.set_enabled("INVARIANT_TO_RESPONSE_WEAKENING")
        out = self.spec._formula_to_asp_str(line, ['guarantee4'], for_clingo=True, hm=hm)
        expected = """
%guarantee -- guarantee4
%	G((g1=false|g2=false))

guarantee(guarantee4).

antecedent_holds(guarantee4,T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S).

consequent_holds(guarantee4,T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,guarantee4,0,0,T,S).

root_consequent_holds(OP,guarantee4,0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tnot_holds_at(g1,T2,S).

consequent_holds(guarantee4,T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,guarantee4,0,1,T,S).

root_consequent_holds(OP,guarantee4,0,1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tnot_holds_at(g2,T2,S).
"""
        self.assertMultiLineEqual(expected.strip(), out.strip())

    def _equiv(self, formula1: str, formula2: str):
        """
        precondition: formula1 and formula2 are spot formulas
        """
        f1 = spot.formula(formula1)
        f2 = spot.formula(formula2)
        return spot.are_equivalent(f1, f2)

    def test_arbiter_compare(self):
        spec_ideal: SpectraSpecification = SpectraSpecification.from_file(
            "../input-files/case-studies/spectra/case_study_1/arbiter/ideal.spectra")
        spec_trivial: SpectraSpecification = SpectraSpecification.from_file(
            "./test_files/out/trivial_solutions/arbiter.spectra")
        self.assertTrue(spec_ideal.implies(spec_trivial, GR1FormulaType.GAR))
        self.assertTrue(spec_ideal.implies(spec_trivial, GR1FormulaType.ASM))

    def test_minepump_compare(self):
        spec_ideal: SpectraSpecification = SpectraSpecification.from_file(
            "../input-files/case-studies/spectra/case_study_1/minepump/ideal.spectra")
        spec_strong: SpectraSpecification = SpectraSpecification.from_file(
            "../input-files/case-studies/spectra/case_study_1/minepump/strong.spectra")
        self.assertTrue(spec_ideal.implied_by(spec_strong, GR1FormulaType.GAR))
        self.assertTrue(spec_ideal.implied_by(spec_strong, GR1FormulaType.ASM))

    def test_minepump_is_trivial(self):
        spec_ideal: SpectraSpecification = SpectraSpecification.from_file(
            "../input-files/case-studies/spectra/case_study_1/minepump/ideal.spectra")
        self.assertFalse(spec_ideal.is_trivial_true(GR1FormulaType.ASM))
        self.assertFalse(spec_ideal.is_trivial_false(GR1FormulaType.ASM))

        spec_strong: SpectraSpecification = SpectraSpecification.from_file(
            "../input-files/case-studies/spectra/case_study_1/minepump/strong.spectra")
        self.assertFalse(spec_strong.is_trivial_true(GR1FormulaType.ASM))
        self.assertFalse(spec_strong.is_trivial_false(GR1FormulaType.ASM))

    def test_minepump_strongest_equivalent_to_best_repair(self):
        spec_strong: SpectraSpecification = SpectraSpecification.from_file(
            "../input-files/case-studies/spectra/case_study_1/minepump/strong.spectra")
        spec_best: SpectraSpecification = SpectraSpecification.from_file(
            "./test_files/expected/minepump_best_repair/merged_14.spectra")

        with use_semantics(PathSemantics.INFINITE):
            self.assertTrue(spec_strong.implies(spec_best, GR1FormulaType.GAR))
            self.assertTrue(spec_best.implies(spec_strong, GR1FormulaType.GAR))
        # On the path (methane & !pump; highwater & methane & pump) the merged
        # `G(methane -> F(X(!pump)))` holds weakly once the path ends, and the
        # strong `G(methane -> X(!pump))` fails.
        with use_semantics(PathSemantics.TRUNCATED):
            self.assertTrue(spec_strong.implies(spec_best, GR1FormulaType.GAR))
            self.assertFalse(spec_best.implies(spec_strong, GR1FormulaType.GAR))

    def test_extract_gr1_expressions_of_type_spot(self):
        spec_ideal: SpectraSpecification = SpectraSpecification.from_file(
            "../input-files/case-studies/spectra/case_study_1/minepump/ideal.spectra")
        spec_strong: SpectraSpecification = SpectraSpecification.from_file(
            "../input-files/case-studies/spectra/case_study_1/minepump/strong.spectra")

        formatter = SpotSpecificationFormatter(GR1FormulaType.ASM)
        spec_ideal_spot: str = spec_ideal.to_formatted_string(formatter)
        self._equiv("!highwater&!methane&G(pump&X(pump)->XX(!highwater))", spec_ideal_spot)
        spec_strong_spot: str = spec_strong.to_formatted_string(formatter)
        self._equiv("!highwater&!methane&G(pump&X(pump)->XX(!highwater))&G(!highwater|!methane)", spec_strong_spot)

        formatter = SpotSpecificationFormatter(GR1FormulaType.GAR)
        spec_ideal_spot: str = spec_ideal.to_formatted_string(formatter)
        self._equiv("!pump&G(highwater&!methane->X(pump))&G(methane->X(!pump))", spec_ideal_spot)
        spec_strong_spot: str = spec_strong.to_formatted_string(formatter)
        self._equiv("!pump&G(highwater->X(pump))&G(methane->X(!pump))", spec_strong_spot)

    def test_extract_gr1_expressions_of_type_spot_no_initial(self):
        spec_ideal: SpectraSpecification = SpectraSpecification.from_file(
            "../input-files/case-studies/spectra/case_study_1/minepump/ideal.spectra")
        spec_strong: SpectraSpecification = SpectraSpecification.from_file(
            "../input-files/case-studies/spectra/case_study_1/minepump/strong.spectra")

        formatter = SpotSpecificationFormatter(GR1FormulaType.ASM, not_initial=True)
        spec_ideal_spot: str = spec_ideal.to_formatted_string(formatter)
        self._equiv("G(pump&X(pump)->XX(!highwater))", spec_ideal_spot)
        spec_strong_spot: str = spec_strong.to_formatted_string(formatter)
        self._equiv("G(pump&X(pump)->XX(!highwater))&G(!highwater|!methane)", spec_strong_spot)

        formatter = SpotSpecificationFormatter(GR1FormulaType.GAR, not_initial=True)
        spec_ideal_spot: str = spec_ideal.to_formatted_string(formatter)
        self._equiv("G(highwater&!methane->X(pump))&G(methane->X(!pump))", spec_ideal_spot)
        spec_strong_spot: str = spec_strong.to_formatted_string(formatter)
        self._equiv("G(highwater->X(pump))&G(methane->X(!pump))", spec_strong_spot)

    def test_weakness_measurement(self):
        spec_ideal: SpectraSpecification = SpectraSpecification.from_file(
            "../input-files/case-studies/spectra/case_study_1/minepump/ideal.spectra")
        spec_strong: SpectraSpecification = SpectraSpecification.from_file(
            "../input-files/case-studies/spectra/case_study_1/minepump/strong.spectra")

        spec_ideal_weakness: Weakness = spec_ideal.get_weakness(None)
        print(spec_ideal_weakness)
        spec_strong_weakness: Weakness = spec_strong.get_weakness(None)
        print(spec_strong_weakness)
        self.assertLessEqual(spec_strong_weakness, spec_ideal_weakness)

        spec_ideal_weakness_asm: Weakness = spec_ideal.get_weakness(GR1FormulaType.ASM)
        print(spec_ideal_weakness_asm)
        spec_strong_weakness_asm: Weakness = spec_strong.get_weakness(GR1FormulaType.ASM)
        print(spec_strong_weakness_asm)
        self.assertLessEqual(spec_strong_weakness_asm, spec_ideal_weakness_asm)

        spec_ideal_weakness_gar: Weakness = spec_ideal.get_weakness(GR1FormulaType.GAR)
        print(spec_ideal_weakness_gar)
        spec_strong_weakness_gar: Weakness = spec_strong.get_weakness(GR1FormulaType.GAR)
        print(spec_strong_weakness_gar)
        self.assertLessEqual(spec_strong_weakness_gar, spec_ideal_weakness_gar)

    def test_weakness_measurement_exception(self):
        spec_trivial: SpectraSpecification = SpectraSpecification.from_file(
            "test_files/out/trivial_solutions/lift_0.spectra")
        spec_trivial_weakness_gar: Weakness = spec_trivial.get_weakness(GR1FormulaType.GAR)
        print(spec_trivial_weakness_gar)

    def test_weakness_measurement_response(self):
        spec_trivial: SpectraSpecification = SpectraSpecification.from_file(
            "test_files/minepump_weakenings/minepump_test_fix_14.spectra")
        spec_trivial_weakness_gar: Weakness = spec_trivial.get_weakness(GR1FormulaType.GAR)
        print(spec_trivial_weakness_gar)
        self.assertGreater(spec_trivial_weakness_gar.d3, 0)
        self.assertIsInstance(spec_trivial_weakness_gar.d3, np.float64)

    def test_weakness_measurement_gar_eq_exception(self):
        spec_trivial: SpectraSpecification = SpectraSpecification.from_file(
            "test_files/arbiter_weakenings/arbiter_trivial.spectra"
        )
        spec_stronger_weakening: SpectraSpecification = SpectraSpecification.from_file(
            "test_files/arbiter_weakenings/arbiter_aw_r1_gw_ev.spectra"
        )
        spec_trivial_weakness_gar: Weakness = spec_trivial.get_weakness(GR1FormulaType.GAR)
        spec_stronger_weakness_gar: Weakness = spec_stronger_weakening.get_weakness(GR1FormulaType.GAR)
        self.assertGreaterEqual(spec_stronger_weakness_gar, spec_trivial_weakness_gar)

    def test_eq_identical_strings(self):
        spec_1 = SpectraSpecification.from_str(spec_perf)
        spec_2 = SpectraSpecification.from_str(spec_perf)
        self.assertEqual(spec_1, spec_2)

    def test_eq_1(self):
        spec_1 = SpectraSpecification.from_str(spec_perf)
        spec_2 = SpectraSpecification.from_str(spec_fixed_perf)
        self.assertEqual(spec_1, spec_2)

    def test_neq_1(self):
        spec_1 = SpectraSpecification.from_str(spec_perf)
        spec_2 = SpectraSpecification.from_str(spec_fixed_imperf)
        self.assertNotEquals(spec_1, spec_2)

    def test_neq_2(self):
        spec_1 = SpectraSpecification.from_str(spec_fixed_imperf)
        spec_2 = SpectraSpecification.from_str(spec_fixed_perf)
        self.assertNotEquals(spec_1, spec_2)

    def test_asm_eq_gar_weaker(self):
        spec_1: SpectraSpecification = SpectraSpecification.from_str(spec_perf)
        spec_2: SpectraSpecification = SpectraSpecification.from_str(spec_asm_eq_gar_weaker)
        self.assertTrue(spec_1.equivalent_to(spec_2, GR1FormulaType.ASM))
        self.assertTrue(spec_1.implies(spec_2, GR1FormulaType.GAR))

    def test_asm_stronger_gar_same(self):
        spec_1 = SpectraSpecification.from_str(spec_perf)
        spec_2 = SpectraSpecification.from_str(spec_asm_stronger_gar_eq)
        self.assertTrue(spec_1.implied_by(spec_2, GR1FormulaType.ASM))
        self.assertTrue(spec_1.equivalent_to(spec_2, GR1FormulaType.GAR))

    def test_specification_equality_between_syntactically_distinct_semantically_equivalent_specifications(self):
        spec_1 = SpectraSpecification.from_str(spec_perf)
        spec_2 = SpectraSpecification.from_str(spec_fixed_perf)
        self.assertNotEquals(spec_perf, spec_fixed_perf)
        self.assertEqual(spec_1, spec_2)

    def test_specification_inequality_between_semantically_distinct_specifications(self):
        spec_1 = SpectraSpecification.from_str(spec_perf)
        spec_2 = SpectraSpecification.from_str(spec_fixed_imperf)
        self.assertNotEquals(spec_1, spec_2)

    def test_specification_sets_do_not_use_semantic_equivalence(self):
        spec_1 = SpectraSpecification.from_str(spec_perf)
        spec_2 = SpectraSpecification.from_str(spec_fixed_perf)
        self.assertNotEquals(spec_perf, spec_fixed_perf)
        self.assertEqual(spec_1, spec_2)
        self.assertNotEquals({spec_1, spec_2}, {spec_1})
