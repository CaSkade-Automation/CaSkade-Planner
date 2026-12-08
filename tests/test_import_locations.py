from pathlib import Path

from rdflib import BNode, Graph, URIRef
from rdflib.namespace import OWL, RDF

from smt_planning.ontology_handling.query_handlers import FileQueryHandler
from smt_planning.smt.StateHandler import StateHandler

"""
These tests check that imports of an ontology can be loaded from local files instead of the web.
An import whose IRI is not resolvable (e.g. an unpublished version) must not be fetched if a local location is given.
"""

PREFIXES = "@prefix owl: <http://www.w3.org/2002/07/owl#> .\n@prefix ex: <http://example.org/terms#> .\n"
UNPUBLISHED_IMPORT = "http://example.org/unpublished/1.0.0"
NESTED_IMPORT = "http://example.org/nested/1.0.0"
IMPORTED_CLASS = URIRef("http://example.org/terms#ImportedClass")
NESTED_CLASS = URIRef("http://example.org/terms#NestedClass")
RELATIVE_CLASS = URIRef("http://example.org/terms#RelativeClass")


def write(path: Path, body: str) -> Path:
	path.parent.mkdir(parents=True, exist_ok=True)
	path.write_text(PREFIXES + body, encoding="utf-8")
	return path


def load(main_file: Path, import_locations: dict) -> Graph:
	FileQueryHandler(str(main_file), import_locations)
	return StateHandler().get_graph()


class TestImportLocations:

	def test_mapped_import_is_loaded_from_local_file(self, tmp_path: Path):
		main_file = write(tmp_path / "main.ttl", f"<http://example.org/main> a owl:Ontology ; owl:imports <{UNPUBLISHED_IMPORT}> .")
		imported_file = write(tmp_path / "imported.ttl", "ex:ImportedClass a owl:Class .")

		graph = load(main_file, {UNPUBLISHED_IMPORT: str(imported_file)})

		assert (IMPORTED_CLASS, RDF.type, OWL.Class) in graph, "Class of the imported ontology should be in the graph"

	def test_mapped_import_of_mapped_file_is_loaded(self, tmp_path: Path):
		main_file = write(tmp_path / "main.ttl", f"<http://example.org/main> a owl:Ontology ; owl:imports <{UNPUBLISHED_IMPORT}> .")
		imported_file = write(tmp_path / "imported.ttl", f"<{UNPUBLISHED_IMPORT}> a owl:Ontology ; owl:imports <{NESTED_IMPORT}> .")
		nested_file = write(tmp_path / "nested.ttl", "ex:NestedClass a owl:Class .")

		graph = load(main_file, {UNPUBLISHED_IMPORT: str(imported_file), NESTED_IMPORT: str(nested_file)})

		assert (NESTED_CLASS, RDF.type, OWL.Class) in graph, "Class of the import of the imported ontology should be in the graph"

	def test_unmapped_relative_import_is_still_loaded(self, tmp_path: Path):
		main_file = write(tmp_path / "main.ttl", f"<http://example.org/main> a owl:Ontology ; owl:imports <{UNPUBLISHED_IMPORT}> .")
		imported_file = write(tmp_path / "lib" / "imported.ttl", f"<{UNPUBLISHED_IMPORT}> a owl:Ontology ; owl:imports <relative.ttl> .")
		write(tmp_path / "lib" / "relative.ttl", "ex:RelativeClass a owl:Class .")

		graph = load(main_file, {UNPUBLISHED_IMPORT: str(imported_file)})

		assert (RELATIVE_CLASS, RDF.type, OWL.Class) in graph, "Class of the relatively imported ontology should be in the graph"

	def test_file_imported_twice_is_loaded_once(self, tmp_path: Path):
		# The same file is imported via a mapped IRI and via a relative IRI. Parsing it twice would duplicate its blank nodes.
		main_file = write(tmp_path / "main" / "main.ttl", f"<http://example.org/main> a owl:Ontology ; owl:imports <{UNPUBLISHED_IMPORT}>, <../lib/list.ttl> .")
		list_file = write(tmp_path / "lib" / "list.ttl", "ex:subject ex:arguments ( 1 2 ) .")

		graph = load(main_file, {UNPUBLISHED_IMPORT: str(list_file)})

		blank_nodes = {node for triple in graph for node in triple if isinstance(node, BNode)}
		assert len(blank_nodes) == 2, "The list of the imported file should be in the graph once"
