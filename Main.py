import argparse
import csv
import sys
from abc import ABC, abstractmethod
from tabulate import tabulate
from typing import List, Dict, Any, Type

REQUIRED_HEADERS = {'name', 'position', 'completed_tasks', 'performance', 'skills', 'team', 'experience_years'}

class DataProcessor:
    def __init__(self, file_paths):
        self.load_paths = file_paths
        self.Data : List[Dict[str,str]] = []

    def _validate_headers(self, headers: List[str]):
        file_header_set = set(headers)
        missing_headers = REQUIRED_HEADERS - file_header_set
        if missing_headers:
            print(f"File is missing required columns {', '.join(missing_headers)}", file=sys.stderr)
            sys.exit(1)

    def load_data(self):
        for path in self.load_paths:
            try:
                with open(path, mode='r', newline='') as file:
                    csv_reader = csv.reader(file)
                    try:
                        headers = next(csv_reader)
                    except StopIteration:
                        print(f"Warning: File {path} is empty.", file=sys.stderr)
                        continue
                    self._validate_headers(headers)
                    file.seek(0)
                    csv_file = csv.DictReader(file)
                    for row in csv_file: 
                        self.Data.append(row)
            except FileNotFoundError:
                print("File Not Found")
                sys.exit(1)
            except Exception as error:
                print(f"Error reading file {path} : {error}")
                sys.exit(1)
        return self.Data

class Report(ABC):
    REPORT_NAME = "Base"
    HEADERS :List[str] = []

    def __init__(self, data: List[Dict[str,str]]):
        self.data = data
    
    def get_headers(self):
        return self.HEADERS
    
    @abstractmethod
    def generateReport(self):
        pass

class AveragePerformancePositionReport(Report):
    REPORT_NAME = "AveragePerformance"
    HEADERS = ["Position", "Average Performance"]

    arr_data : Dict[str, List[float]] = {}

    def __init__(self, data: List[Dict[str,str]]):
        super().__init__(data)
        self.arr_data: Dict[str, List[float]] = {}

    def generateReport(self):
        for row in self.data:
        
            try:
                position = row['position']
                performance = float(row['performance'])
                if position not in self.arr_data:
                    self.arr_data[position] = []
                self.arr_data[position].append(performance)
            except KeyError:
                print("keyError", file=sys.stderr)
            except ValueError:
                print("Incorrect value", file=sys.stderr)
            except Exception as error:
                print(f"Error: {error}")
    
        report_data: List[Dict[str, Any]] = []
        for position, performance in self.arr_data.items():
            avg_perf = sum(performance)/len(performance)
            report_data.append({
                "Position": position,
                "Average Performance" : avg_perf
            })
        sorted_data = sorted(
            report_data, key = lambda x: x["Average Performance"], reverse= True
        )
        return [[item['Position'], round(item['Average Performance'], 2)] for item in sorted_data]

REPORT_MAP: Dict[str, Type[Report]] = {
AveragePerformancePositionReport.REPORT_NAME: AveragePerformancePositionReport,
}

def main():
    parser = argparse.ArgumentParser(description="Reports Generator")
    parser.add_argument('--files', nargs='+', required=True, help = "Path or paths to CSV-files")
    report_choices = list(REPORT_MAP.keys())
    parser.add_argument(
        '--report', 
        type=str, 
        choices=report_choices, 
        required=True,
        help=f"Report Name. Allowed Reports: {', '.join(report_choices)}."
    )
    args = parser.parse_args()
    try:
        processor = DataProcessor(args.files)
        all_data = processor.load_data()
    except Exception as error:
        print(f"Loading error: {error}", file=sys.stderr)
        sys.exit(0)
    
    if not all_data:
        print("Data not found or Files is empty", file=sys.stderr)
        sys.exit(0)

    report_class = REPORT_MAP[args.report]

    report_instance = report_class(all_data)

    try:
        report_body = report_instance.generateReport()
        report_headers = report_instance.get_headers()
    except Exception as e:
        print(f"Generating report error: {args.report}: {e}", file=sys.stderr)
        return

    display_name = report_instance.REPORT_NAME

    print(f"\n Report: {display_name.upper()} ")

    print(tabulate(report_body, headers=report_headers, tablefmt="fancy_grid"))
    print("\n")

if __name__ == "__main__":
    main()