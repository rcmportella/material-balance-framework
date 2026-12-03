import unittest
from datetime import datetime
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from openpyxl import Workbook, load_workbook

from examples import extrapola_producao_pocos
from examples.extrapola_producao_pocos import ProductionDeclineApp


def make_well(name, fluid, operation, rate, dates, **kwargs):
    return {
        "name": name,
        "fluido": fluid,
        "operacao": operation,
        "start_date": dates[0],
        "qi": rate,
        "resolved_dates": dates,
        "resolved_q": [rate] * len(dates),
        "resolved_cum": [rate * (date - dates[0]).days for date in dates],
        "resolved_t_years": [0.0] * len(dates),
        "modelo": "constant",
        "L": 0.2,
        **kwargs,
    }


class OperationExportTests(unittest.TestCase):
    def test_sheets_align_fluids_and_total_operations(self):
        january = datetime(2026, 1, 15)
        february = datetime(2026, 2, 1)
        march = datetime(2026, 3, 1)
        wells = [
            make_well("oil", "oil", "Produzindo", 12, [january, february], constante=0.5),
            make_well("gas1", "gas", "Produzindo", 10, [february, march], cond=0.1),
            make_well("gas2", "gas", "Intervenção", 20, [february, march], cond=0.1),
            make_well("gas3", "gas", "Perfuração", 30, [february, march], cond=0.1),
        ]
        app = ProductionDeclineApp.__new__(ProductionDeclineApp)
        workbook = Workbook()
        app._add_operation_flow_sheet(workbook, wells)
        app._add_operation_cumulative_sheet(workbook, wells)
        output = BytesIO()
        workbook.save(output)
        output.seek(0)
        workbook = load_workbook(output, data_only=True)

        flow = list(workbook["vazao_conc_operacao"].values)
        cumulative = list(workbook["acum_conc_operacao"].values)
        self.assertEqual(len(flow[0]), 37)
        self.assertEqual(len(set(flow[0])), 37)
        self.assertEqual([row[0] for row in flow[1:]], ["15/01/2026", "01/02/2026", "01/03/2026"])
        self.assertEqual([row[0] for row in cumulative[1:]], [row[0] for row in flow[1:]])

        # A non-associated gas series starts in February; January remains blank.
        self.assertEqual(flow[1][13:19], ("Gás não associado (GASN)", None, None, None, None, "10³ m³/dia"))
        self.assertEqual(flow[2][1:7], ("Gás", 16, 20, 30, 66, "10³ m³/dia"))
        self.assertEqual(flow[2][7:13], ("Gás associado (GASA)", 6, 0, 0, 6, "10³ m³/dia"))
        self.assertEqual(flow[2][13:19], ("Gás não associado (GASN)", 10, 20, 30, 60, "10³ m³/dia"))
        self.assertEqual(flow[2][19:25], ("Óleo", 12, 0, 0, 12, "m³/dia"))
        self.assertEqual(flow[2][25:31], ("Condensado", 1, 2, 3, 6, "m³/dia"))
        self.assertEqual(flow[2][31:37], ("Água", 4.4, 4, 6, 14.4, "m³/dia"))
        self.assertEqual(cumulative[2][1:7], ("Gás", 102, 0, 0, 102, "10³ m³"))
        self.assertEqual(cumulative[2][19:25], ("Óleo", 204, 0, 0, 204, "m³"))
        self.assertEqual(cumulative[2][31:37], ("Água", 40.8, 0, 0, 40.8, "m³"))

    def test_empty_wells_keep_all_fluid_columns(self):
        app = ProductionDeclineApp.__new__(ProductionDeclineApp)
        workbook = Workbook()
        app._add_operation_flow_sheet(workbook, [])
        app._add_operation_cumulative_sheet(workbook, [])
        for name in ("vazao_conc_operacao", "acum_conc_operacao"):
            self.assertEqual(workbook[name].max_row, 1)
            self.assertEqual(workbook[name].max_column, 37)

    def test_class_fluid_cumulative_sheet_has_adjacent_fluid_blocks(self):
        dates = [datetime(2026, 1, 1), datetime(2026, 2, 1)]
        wells = [
            make_well("oil", "oil", "Produzindo", 10, dates, classe="PDP", constante=0.5),
            make_well("gas", "gas", "Produzindo", 20, dates, classe="PUD", cond=0.1),
        ]
        app = ProductionDeclineApp.__new__(ProductionDeclineApp)
        workbook = Workbook()
        app._add_class_fluid_cumulative_sheet(workbook, wells)
        rows = list(workbook["acum_conc_classe_fluido"].values)

        self.assertEqual(len(rows[0]), 26)
        self.assertEqual(rows[0][0], "Data")
        self.assertEqual(rows[0][1], "Acumulada PDP - Óleo (m³)")
        self.assertEqual(rows[0][6], "Acumulada PDP - Gás (10³ m³)")
        self.assertEqual(rows[0][21], "Acumulada PDP - Condensado (m³)")
        self.assertEqual([row[0] for row in rows[1:]], ["01/01/2026", "01/02/2026"])
        self.assertEqual(rows[2][1], 310)  # oil PDP: 10 m³/d * 31 d
        self.assertEqual(rows[2][8], 620)  # total gas PUD: 20 * 31

    def test_export_results_saves_operation_and_fluid_units(self):
        dates = [datetime(2026, 1, 1), datetime(2026, 2, 1)]
        well = make_well("gas", "gas", "Produzindo", 10, dates, cond=0.1)
        app = ProductionDeclineApp.__new__(ProductionDeclineApp)
        app.wells = {"gas": well}
        with TemporaryDirectory() as directory:
            app.workbook_path = Path(directory) / "input.xlsx"
            target = Path(directory) / "output.xlsx"
            with patch.object(extrapola_producao_pocos, "filedialog") as dialog, \
                    patch.object(extrapola_producao_pocos, "messagebox") as messages:
                dialog.asksaveasfilename.return_value = str(target)
                app.export_results()
                messages.showerror.assert_not_called()
                messages.showinfo.assert_called_once()

            workbook = load_workbook(target, data_only=True)
            for name in ("vazao_conc_operacao", "acum_conc_operacao"):
                self.assertEqual(workbook[name].max_column, 37)
                self.assertEqual(workbook[name].cell(2, 2).value, "Gás")
                self.assertEqual(workbook[name].cell(2, 6).value, 10 if name.startswith("vazao") else 0)
            self.assertEqual(workbook["vazao_conc_fluido"].cell(1, 8).value, "Unidade")
            self.assertEqual(workbook["acum_conc_fluido"].cell(1, 8).value, "Unidade")


if __name__ == "__main__":
    unittest.main()
