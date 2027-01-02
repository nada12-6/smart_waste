from math import cos, radians
from pathlib import Path
from typing import Annotated
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from data.generated_data import generer_poubelles, table_poubelles
from model.instance import DEPOT
from utils.faisabilite import verifier_faisabilite
from api.adapters import comparer, AMELIORATIONS, depuis_tables
from api.exact import EXACTES, calcul_exact

app = FastAPI(title="Smart Waste")
DX = 111.195 * cos(radians(31.63))
DY = 111.195


class Generation(BaseModel):
    n: int = Field(ge=1, le=300)
    seed: int = Field(ge=0, le=2**32-1)
    threshold: int = Field(ge=0, le=100)
    capacity: int = Field(gt=0, le=10000)


class Point(BaseModel):
    lat: float = Field(ge=-85, le=85)
    lng: float = Field(ge=-180, le=180)

    def xy(self):
        return (5 + (self.lng+8.006)*DX, 5 + (self.lat-31.632)*DY)


class Bin(Point):
    id: int = Field(gt=0)
    fill: int = Field(ge=0, le=100)


class Scenario(BaseModel):
    depot: Point
    bins: list[Bin] = Field(max_length=300)
    caps: list[Annotated[int, Field(gt=0, le=100000)]] = Field(min_length=1, max_length=20)
    threshold: int = Field(ge=0, le=100)
    capacity: int = Field(gt=0, le=10000)
    method: str = "cw"


@app.get("/api/algorithms")
def algorithms():
    return [{"id":"cw", "name":"Clarke-Wright"}]+[
        {"id":k,"name":v[0]} for k,v in AMELIORATIONS.items()] + [
        {"id": k, "name": nom, "maxBins": limite, "seconds": secondes}
        for k, (nom, _, limite, secondes) in EXACTES.items()]


@app.post("/api/instances/generate")
def generate(g: Generation):
    df = generer_poubelles(g.n, g.seed, g.threshold, g.capacity)
    return {"poubelles":df.to_dict("records"), "depot":DEPOT,
            "bins":[dict(id=b.id, lat=31.632+(b.y-5)/DY,
                         lng=-8.006+(b.x-5)/DX, fill=b.remplissage)
                    for b in df.itertuples()]}


def preparer(s):
    ids = [b.id for b in s.bins]
    if len(set(ids)) != len(ids):
        raise HTTPException(422,"Identifiants dupliqués.")
    coords = np.array([b.xy() for b in s.bins]).reshape(-1,2)
    df = table_poubelles(ids, coords, s.capacity, [b.fill for b in s.bins], s.threshold)
    camions = pd.DataFrame({"id":range(1,len(s.caps)+1), "capacite":s.caps})
    instance = depuis_tables(df, camions, s.depot.xy())
    ok, message = verifier_faisabilite(instance)
    if not ok:
        raise HTTPException(422,message)
    return instance


def calcul(s, methode):
    if methode != "cw" and methode not in AMELIORATIONS:
        raise HTTPException(422,"Méthode inconnue.")
    instance = preparer(s)
    try:
        return comparer(instance, methode)
    except (ValueError, RuntimeError) as error:
        raise HTTPException(422,str(error)) from error


@app.post("/api/solve")
def solve(s: Scenario):
    if s.method in EXACTES:
        return calcul_exact(preparer(s), s.method)
    return calcul(s,s.method)[-1]


@app.post("/api/compare")
def compare(s: Scenario):
    if s.method in EXACTES:
        instance = preparer(s)
        exact = calcul_exact(instance, s.method)
        try:
            base = comparer(instance, "cw")[0]
        except (ValueError, RuntimeError) as error:
            base = dict(method="cw", status="error", message=str(error))
        return [base, exact]
    return calcul(s,"tabou" if s.method=="cw" else s.method)


dist = Path(__file__).resolve().parents[1]/"frontend"/"dist"
if dist.exists():
    app.mount("/",StaticFiles(directory=dist,html=True))
