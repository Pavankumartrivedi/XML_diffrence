import xml.etree.ElementTree as ET
import tkinter as tk
from tkinter import filedialog, messagebox

TRANSFORMATION_SPECIFIC_FIELDS = {
    'SOURCEQUALIFIER': ['FILTER', 'USER_DEFINED_JOIN', 'SQL_QUERY', 'SORTED_PORTS', 'SELECT_DISTINCT'],
    'AGGREGATOR': ['GROUPBY', 'AGGREGATE'],
    'ROUTER': ['GROUP'],
    'JOINER': ['JOIN_CONDITION', 'JOIN_TYPE', 'MASTER'],
    'RANK': ['RANK_PORT', 'TOP_N', 'SORT_DIRECTION'],
    'XMLSOURCEQUALIFIER': ['PORTS', 'XML_SCHEMA'],
    'TRANSACTIONCONTROL': ['EXPRESSION'],
    'LOOKUP': ['LOOKUP_TABLE', 'LOOKUP_CONDITION', 'LOOKUP_TYPE'],
    'NORMALIZER': ['NORMALIZER_PORTS'],
    'JAVA': ['JAVA_CODE'],
    'SQL': ['SQL_QUERY'],
    'EXPRESSION': ['EXPRESSION'],
    'APPLICATIONSOURCEQUALIFIER': ['PROPERTIES'],
    'CUSTOM': ['DLL', 'PROCEDURE'],
    'DATAMASKING': ['MASK_RULES'],
    'EXTERNALPROCEDURE': ['PROCEDURE_REF'],
    'FILTER': ['FILTER'],
    'HTTP': ['URL', 'PORT'],
    'INPUT': [],
    'OUTPUT': [],
    'SEQUENCEGENERATOR': ['START_VALUE', 'INCREMENT_BY', 'RESET'],
    'SORTER': ['SORT_KEY', 'ORDER', 'DISTINCT'],
    'STOREDPROCEDURE': ['PROCEDURE_NAME', 'PARAMETERS'],
    'UNION': ['GROUPS'],
    'UNSTRUCTUREDDATA': ['DATA_DEF'],
    'UPDATESTRATEGY': ['STRATEGY'],
    'XMLGENERATOR': ['OUTPUT_SCHEMA'],
    'XMLPARSER': ['XML_SCHEMA', 'PARSE_RULES'],
    'B2B': ['PARTNERS', 'MESSAGE_TYPE', 'PROCESSING_OPTIONS']
}

def get_child_text(elem, tag):
    found = elem.find(tag)
    if found is not None:
        return (found.text or '').strip()
    return None

def compare_specific_transformation_parts(type_name, t1, t2, path, diffs):
    fields = TRANSFORMATION_SPECIFIC_FIELDS.get(type_name, [])
    for field in fields:
        val1 = get_child_text(t1, field)
        val2 = get_child_text(t2, field)
        if val1 != val2:
            diffs.append(f'[{type_name}] {field} changed in "{t1.attrib.get("name")}" at {path}: "{val1}" → "{val2}"')

    # FILTER and EXPRESSION checks
    f1 = t1.find("FILTER")
    f2 = t2.find("FILTER")
    cond1 = f1.attrib.get('condition') if f1 is not None else None
    cond2 = f2.attrib.get('condition') if f2 is not None else None
    if cond1 != cond2:
        diffs.append(f'[FILTER] Condition in "{t1.attrib.get("name")}" at {path}: "{cond1}" → "{cond2}"')

    e1 = t1.find("EXPRESSION")
    e2 = t2.find("EXPRESSION")
    expr1 = (e1.text or '').strip() if e1 is not None else None
    expr2 = (e2.text or '').strip() if e2 is not None else None
    if expr1 != expr2:
        diffs.append(f'[EXPRESSION] Changed in "{t1.attrib.get("name")}" at {path}: "{expr1}" → "{expr2}"')

def get_child_dict_by_name(children):
    d = {}
    for child in children:
        key = (child.attrib.get('type', '').upper(), child.attrib.get('name'))
        if key not in d:
            d[key] = []
        d[key].append(child)
    return d

def compare_transformations(t1, t2, path):
    diffs = []
    type1 = t1.attrib.get('type', '').upper()
    type2 = t2.attrib.get('type', '').upper()
    name = t1.attrib.get('name')

    if type1 != type2:
        diffs.append(f'Transformation type changed at {path}/{name}: {type1} → {type2}')

    for attr in set(t1.attrib.keys()).union(t2.attrib.keys()):
        v1 = t1.attrib.get(attr)
        v2 = t2.attrib.get(attr)
        if v1 != v2:
            diffs.append(f'[{type1}] Attribute "{attr}" in "{name}" at {path}: "{v1}" → "{v2}"')

    fields1 = {f.attrib.get('name'): f.attrib.get('datatype') for f in t1.findall("FIELD")}
    fields2 = {f.attrib.get('name'): f.attrib.get('datatype') for f in t2.findall("FIELD")}
    for field in set(fields1.keys()).union(fields2.keys()):
        dt1 = fields1.get(field)
        dt2 = fields2.get(field)
        if dt1 and not dt2:
            diffs.append(f'[{type1}] Field "{field}" removed from "{name}" at {path}')
        elif dt2 and not dt1:
            diffs.append(f'[{type1}] Field "{field}" added to "{name}" at {path} (datatype "{dt2}")')
        elif dt1 != dt2:
            diffs.append(f'[{type1}] Field "{field}" datatype in "{name}" at {path}: "{dt1}" → "{dt2}"')

    compare_specific_transformation_parts(type1, t1, t2, path, diffs)
    return diffs

def detailed_compare(folder1, folder2):
    diffs = []
    if folder1.attrib.get('name') != folder2.attrib.get('name'):
        diffs.append(f'Folder name: "{folder1.attrib.get("name")}" → "{folder2.attrib.get("name")}"')
    if folder1.attrib.get('version') != folder2.attrib.get('version'):
        diffs.append(f'Folder version: "{folder1.attrib.get("version")}" → "{folder2.attrib.get("version")}"')

    maps1 = {m.attrib['name']: m for m in folder1.findall('MAPPING')}
    maps2 = {m.attrib['name']: m for m in folder2.findall('MAPPING')}
    for m in set(maps1.keys()).union(maps2.keys()):
        if m not in maps2:
            diffs.append(f'Mapping "{m}" removed')
            continue
        if m not in maps1:
            diffs.append(f'Mapping "{m}" added')
            continue
        m1 = maps1[m]
        m2 = maps2[m]
        t1 = get_child_dict_by_name(m1.findall('TRANSFORMATION'))
        t2 = get_child_dict_by_name(m2.findall('TRANSFORMATION'))
        for t in set(t1.keys()).union(t2.keys()):
            if t not in t2:
                diffs.append(f'Transformation "{t[1]}" (type {t[0]}) removed from mapping "{m}"')
                continue
            if t not in t1:
                diffs.append(f'Transformation "{t[1]}" (type {t[0]}) added to mapping "{m}"')
                continue
            tr1_list = t1[t]
            tr2_list = t2[t]
            for i in range(min(len(tr1_list), len(tr2_list))):
                diffs.extend(compare_transformations(tr1_list[i], tr2_list[i], f'Mapping "{m}"'))
            if len(tr1_list) > len(tr2_list):
                diffs.append(f'Extra instances of transformation "{t[1]}" (type {t[0]}) removed from mapping "{m}"')
            elif len(tr2_list) > len(tr1_list):
                diffs.append(f'Extra instances of transformation "{t[1]}" (type {t[0]}) added to mapping "{m}"')
    return diffs

class XMLCompareApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Informatica PowerCenter XML Comparator (Detailed with Output File)")

        self.file1_path = tk.StringVar()
        self.file2_path = tk.StringVar()

        tk.Label(root, text="Select first XML file:").grid(row=0, column=0, sticky="w")
        tk.Entry(root, textvariable=self.file1_path, width=60).grid(row=0, column=1)
        tk.Button(root, text="Browse", command=self.browse_file1).grid(row=0, column=2)
        tk.Label(root, text="Select second XML file:").grid(row=1, column=0, sticky="w")
        tk.Entry(root, textvariable=self.file2_path, width=60).grid(row=1, column=1)
        tk.Button(root, text="Browse", command=self.browse_file2).grid(row=1, column=2)
        tk.Button(root, text="Compare", command=self.compare_files).grid(row=2, column=1, pady=10)

        self.result_text = tk.Text(root, width=100, height=30)
        self.result_text.grid(row=3, column=0, columnspan=3)

    def browse_file1(self):
        file_path = filedialog.askopenfilename(filetypes=[("XML files", "*.xml")])
        if file_path:
            self.file1_path.set(file_path)

    def browse_file2(self):
        file_path = filedialog.askopenfilename(filetypes=[("XML files", "*.xml")])
        if file_path:
            self.file2_path.set(file_path)

    def compare_files(self):
        file1 = self.file1_path.get()
        file2 = self.file2_path.get()
        if not file1 or not file2:
            messagebox.showerror("Error", "Please select both XML files to compare.")
            return

        try:
            tree1 = ET.parse(file1)
            tree2 = ET.parse(file2)
            folder1 = tree1.getroot().find('FOLDER')
            folder2 = tree2.getroot().find('FOLDER')
            diffs = detailed_compare(folder1, folder2)
            self.result_text.delete(1.0, tk.END)

            if diffs:
                for diff in diffs:
                    self.result_text.insert(tk.END, diff + "\n")
                # Save output to a text file
                with open("comparison_output.txt", "w", encoding="utf-8") as f:
                    for diff in diffs:
                        f.write(diff + "\n")
                messagebox.showinfo("Success", "Comparison finished.\nResults saved to comparison_output.txt")
            else:
                self.result_text.insert(tk.END, "No differences found.")
                with open("comparison_output.txt", "w", encoding="utf-8") as f:
                    f.write("No differences found.\n")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to parse XML files or compare: {e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = XMLCompareApp(root)
    root.mainloop()
