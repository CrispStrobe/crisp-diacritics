"""Pack each self-contained OpenType rule group independently to bound memory use."""

from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables.otBase import OTTableWriter


class PackedClassSet(ot.ChainSubClassSet):
    """Keep the individual rules out of the global GSUB packing graph.

    A ChainSubClassSet only has internal offsets. Its rules contain class
    and lookup indices, so they can be encoded before the font is saved.
    """
    def __init__(self, group):
        block = OTTableWriter(tableTag="GSUB")
        group.compile(block, None)
        self.data = block.getAllData()

    def compile(self, writer, font):
        writer.writeData(self.data)
