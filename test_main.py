import pytest
import tempfile
import os
import sys
from io import StringIO
from unittest.mock import patch

from Main import DataProcessor, AveragePerformancePositionReport, REPORT_MAP, REQUIRED_HEADERS, Report, main

TEST_DATA_FULL_SET = """name,position,completed_tasks,performance,skills,team,experience_years
Alex Ivanov,Backend Developer,45,4.8,Python,API Team,5
Maria Petrova,Frontend Developer,38,4.7,React,Web Team,4
John Smith,Data Scientist,29,4.6,ML,AI Team,3
Anna Lee,DevOps Engineer,52,4.9,AWS,Infrastructure Team,6
Mike Brown,QA Engineer,41,4.5,Selenium,Testing Team,4
Ivan Sidorov,Backend Developer,30,4.2,SQL,API Team,2
Olga Sviridova,Frontend Developer,50,4.8,Vue,Web Team,3
"""

TEST_DATA_MISSING_PERFORMANCE = """name,position,completed_tasks,skills,team,experience_years
Alex Ivanov,Backend Developer,45,Python,API Team,5
"""

TEST_DATA_INVALID_PERFORMANCE = """name,position,completed_tasks,performance,skills,team,experience_years
Error Person,Broken Position,10,not_a_number,skill,Team,1
"""


@pytest.fixture
def create_csv_file():
    temp_files = []
    
    def _creator(content: str):
        temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, encoding='utf-8')
        try:
            temp_file.write(content)
        finally:
            temp_file.close()
        
        temp_files.append(temp_file.name)
        return temp_file.name

    yield _creator
    for fp in temp_files:
        if os.path.exists(fp):
            os.remove(fp)

@pytest.fixture
def create_empty_csv_file():
    temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, encoding='utf-8')
    temp_file.close()
    yield temp_file.name
    os.remove(temp_file.name)

def test_processor_load_multiple_files_success(create_csv_file):
    file_path_1 = create_csv_file(TEST_DATA_FULL_SET)
    file_path_2 = create_csv_file(TEST_DATA_FULL_SET)
    
    processor = DataProcessor([file_path_1, file_path_2])
    data = processor.load_data()
    
    assert len(data) == 14 
    assert data[0]['name'] == 'Alex Ivanov'

def test_processor_file_not_found():
    processor = DataProcessor(['non_existent_file.csv'])

    with patch('sys.exit') as mock_exit:
        with patch('sys.stderr', new=StringIO()): 
            processor.load_data()
            mock_exit.assert_called_with(1)

def test_main_no_data_found(create_empty_csv_file):
    empty_file = create_empty_csv_file
    with patch('sys.argv', ['Main.py', '--files', empty_file, '--report', AveragePerformancePositionReport.REPORT_NAME]):
        with patch('sys.exit') as mock_exit:
            with patch('sys.stderr', new=StringIO()) as mock_stderr:
                main()
                assert "Data not found or Files is empty" in mock_stderr.getvalue()
                mock_exit.assert_called_with(0)

def test_processor_missing_required_column(create_csv_file):
    file_path = create_csv_file(TEST_DATA_MISSING_PERFORMANCE)
    processor = DataProcessor([file_path])
    
    with patch('sys.exit') as mock_exit:
        with patch('sys.stderr', new=StringIO()) as mock_stderr:
            processor.load_data()
            mock_exit.assert_called_with(1) 
            assert "File is missing required columns" in mock_stderr.getvalue()
            assert "performance" in mock_stderr.getvalue()


def test_performance_report_generation(create_csv_file):
    file_path = create_csv_file(TEST_DATA_FULL_SET)
    processor = DataProcessor([file_path])
    data = processor.load_data()
    
    report = AveragePerformancePositionReport(data)
    report_body = report.generateReport()
    
    assert len(report_body) == 5

    assert report.get_headers() == ["Position", "Average Performance"]

    assert report_body[0][0] == 'DevOps Engineer'
    assert report_body[0][1] == 4.9
    
    assert report_body[1][0] == 'Frontend Developer'
    assert report_body[1][1] == 4.75

    assert report_body[2][0] == 'Data Scientist'
    assert report_body[2][1] == 4.6

    assert report_body[3][1] == 4.5
    assert report_body[4][1] == 4.5

def test_performance_report_invalid_performance_value(create_csv_file):
    file_path = create_csv_file(TEST_DATA_INVALID_PERFORMANCE)
    processor = DataProcessor([file_path])
    data = processor.load_data()
    
    report = AveragePerformancePositionReport(data)
    with patch('sys.stderr', new=StringIO()) as mock_stderr:
        report_body = report.generateReport()
        assert "Incorrect value" in mock_stderr.getvalue()
        assert len(report_body) == 0

def test_report_map_contains_performance_report():
    assert AveragePerformancePositionReport.REPORT_NAME in REPORT_MAP
    assert REPORT_MAP[AveragePerformancePositionReport.REPORT_NAME] is AveragePerformancePositionReport

def test_base_report_contract():
    assert issubclass(AveragePerformancePositionReport, Report)
    assert  AveragePerformancePositionReport.HEADERS == ["Position", "Average Performance"]