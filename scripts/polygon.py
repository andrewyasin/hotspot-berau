"""Fallback for installations without Shapely. Polygon holes use even-odd parity."""
import json
from common import DESA_BOUNDARY

def inside(x, y, ring):
    hit = False
    a,b = ring[-1][:2]
    for pair in ring:
        c,d = pair[:2]
        if (b > y) != (d > y) and x < (c-a)*(y-b)/(d-b)+a:
            hit = not hit
        a,b = c,d
    return hit

class Villages:
    def __init__(self):
        self.names, self.parts = [], []
        with open(DESA_BOUNDARY, encoding='utf8') as f:
            for ft in json.load(f)['features']:
                p,g = ft['properties'],ft['geometry']
                self.names.append(p['desa'])
                polygons = g['coordinates']
                if g['type']=='Polygon':
                    polygons=[polygons]
                for poly in polygons:
                    xs,ys = zip(*poly[0])
                    self.parts.append((min(xs),min(ys),max(xs),max(ys),poly,p))

    def assign_with_parent(self, xs, ys):
        villages, districts = [], []
        for x,y in zip(xs,ys):
            match = {}
            for a,b,c,d,poly,p in self.parts:
                if a<=x<=c and b<=y<=d and sum(inside(x,y,r) for r in poly)%2:
                    match=p
            villages.append(match.get('desa'))
            districts.append(match.get('kecamatan'))
        return villages,districts
