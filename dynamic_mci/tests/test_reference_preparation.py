"""Reference preparation must preserve capacity fields, scenarios and gold files."""
import csv
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments.prepare_reference_data import BASE,build_reference_inventory,prepare_scenario,read,sha


def write(path,rows):
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w',encoding='utf-8',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(rows)


class ReferencePreparationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.scenario=self.root/'scenario';self.refs=self.root/'reference';self.refs.mkdir()
        shutil.copytree(BASE/'data/scenarios/camden_yards_dynamic',self.scenario)
        for name in ('hospitals_baltimore.csv','stations_baltimore.csv'):
            shutil.copy2(BASE/'data/reference'/name,self.refs/name)

    def test_preserves_beds_entrances_and_additional_fields(self):
        rows=read(self.scenario/'hospitals.csv')
        rows[0].update(available_beds='17',ambulance_entrance_lat='39.2882',ambulance_entrance_lon='-76.6239',scenario_note='preserve me')
        write(self.scenario/'hospitals.csv',rows)
        hospitals,_,report=build_reference_inventory(self.scenario,self.refs)
        h=hospitals[0]
        self.assertEqual(h['available_beds'],'17');self.assertEqual(h['scenario_note'],'preserve me')
        self.assertEqual(h['ambulance_entrance_lat'],'39.2882')
        self.assertEqual((h['licensed_beds_fy2026'],h['imap_license_capacity']),('760','772'))
        self.assertEqual(report['field_sources']['hospitals'][h['hospital_id']]['available_beds'],'SCENARIO_PRESERVED')

    def test_write_backups_idempotence_and_no_inventory_or_source_changes(self):
        protected=['patients.csv','patient_dynamics.csv','ambulances.csv','response_units.csv','ems_personnel.csv','hospital_compatibility.csv']
        before={name:sha(self.scenario/name) for name in protected}
        source_hashes={p.name:sha(p) for p in self.refs.iterdir()}
        result=prepare_scenario(self.scenario,True,self.refs,self.root/'backups')
        self.assertTrue(Path(result['backup_directory']).is_dir())
        self.assertTrue((self.scenario/'reference_data_provenance.json').is_file())
        second=prepare_scenario(self.scenario,True,self.refs,self.root/'backups')
        self.assertTrue(second['idempotent_no_changes'])
        self.assertEqual(before,{name:sha(self.scenario/name) for name in protected})
        self.assertEqual(source_hashes,{p.name:sha(p) for p in self.refs.iterdir()})

    def test_dry_run_does_not_write_or_drop_columns_missing_from_reference(self):
        reference=read(self.refs/'hospitals_baltimore.csv')
        for row in reference:row.pop('licensed_beds_fy2026');row.pop('imap_license_capacity')
        write(self.refs/'hospitals_baltimore.csv',reference)
        before={p.name:sha(p) for p in self.scenario.iterdir() if p.is_file()}
        hospitals,_,_=build_reference_inventory(self.scenario,self.refs)
        self.assertEqual(hospitals[0]['licensed_beds_fy2026'],'760')
        prepare_scenario(self.scenario,False,self.refs)
        self.assertEqual(before,{p.name:sha(p) for p in self.scenario.iterdir() if p.is_file()})

    def test_new_hospital_without_approved_capacity_is_rejected(self):
        rows=read(self.refs/'hospitals_baltimore.csv');new=dict(rows[0]);new['hospital_id']='H_NEW';rows.append(new)
        write(self.refs/'hospitals_baltimore.csv',rows)
        with self.assertRaisesRegex(ValueError,'No approved available_beds'):
            build_reference_inventory(self.scenario,self.refs)

    def test_same_id_different_hospital_requires_crosswalk(self):
        rows=read(self.refs/'hospitals_baltimore.csv');rows[0]['latitude']='40.0';write(self.refs/'hospitals_baltimore.csv',rows)
        with self.assertRaisesRegex(ValueError,'crosswalk'):
            build_reference_inventory(self.scenario,self.refs)

    def test_scenario_only_staging_site_and_exit_are_retained(self):
        rows=read(self.scenario/'stations.csv');site=dict(rows[0])
        site.update(station_id='STAGING_TEST',station_name='Scenario staging fixture',
                    vehicle_exit_lat='39.2800',vehicle_exit_lon='-76.6100')
        rows.append(site);write(self.scenario/'stations.csv',rows)
        _,stations,_=build_reference_inventory(self.scenario,self.refs)
        preserved=next(row for row in stations if row['station_id']=='STAGING_TEST')
        self.assertEqual(preserved['station_name'],'Scenario staging fixture')
        self.assertEqual(preserved['vehicle_exit_lat'],'39.2800')


if __name__=='__main__':unittest.main()
