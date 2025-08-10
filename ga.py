#!/usr/bin/env python3
import pathlib
import json

import numpy as np
from pymoo.algorithms.moo.nsga2 import NSGA2
from pymoo.core.problem import ElementwiseProblem
from pymoo.factory import get_sampling, get_crossover, get_mutation
from pymoo.factory import get_termination
from pymoo.optimize import minimize

class Item:
  def __init__(self, min, max, count=1):
    self.min = min
    self.max = max
    self.count = count

  def lowerbound(self):
    return [self.min] * self.count
  def upperbound(self):
    return [self.max] * self.count
  def decode(self, chromosome):
    return chromosome[:self.count], chromosome[self.count:]     

class Composite:
  def __init__(self, items, count):
    self.count = count
    self.items = items
  
  def lowerbound(self):
    return sum((item.lowerbound() for item in self.items.values()), []) * self.count
  def upperbound(self):
    return sum((item.upperbound() for item in self.items.values()), []) * self.count
  def decode(self, chromosome):
    result = []
    for i in range(self.count):
      result1 = {}
      for key, value in self.items.items():
        print(key, value)
        decoded, chromosome = value.decode(chromosome)
        result1[key] = decoded
      result.append(result1)
    return chromosome, result

# class TestSuiteSpec(Composite):
#   def __init__(self, items, count):
#     super().__init__(items, count)

#   def decode(self, chromosome)    

BROKER_COUNT=3
SHAREHOLDER_COUNT=3

MAX_PRICE=4
MAX_QUANTITY=4
MAX_MIN_QTY=2
MAX_DISCLOSED_QTY=2

MAX_TC_SIZE=30
MAX_TS_SIZE=1

OT_LIMIT=0
OT_ICEBERG=OT_LIMIT+1
OT_MARKET=OT_ICEBERG+1
ORDER_TYPE_COUNT=OT_MARKET+1

SELL=0
BUY=1

chromosome_spec = Composite({
  "test_suite": Composite({
    "include": Item(min=0, max=1),
    "credits": Item(min=10, max=50, count=BROKER_COUNT),
    "shares": Item(min=2, max=15, count=SHAREHOLDER_COUNT),
    "reference_price": Item(min=0, max=MAX_PRICE),
    "test_cases": Composite({
      "order_type": Item(min=1, max=ORDER_TYPE_COUNT),
      "order_id": Item(min=0, max=MAX_TC_SIZE*3-1), # why?
      "broker_id": Item(min=1, max=BROKER_COUNT),
      "shareholder_id": Item(min=1, max=SHAREHOLDER_COUNT),
      "price": Item(min=0, max=MAX_PRICE),
      "quantity": Item(min=0, max=MAX_QUANTITY),
      "side": Item(min=SELL, max=BUY),
      "minimum_quantity": Item(min=0, max=MAX_MIN_QTY),
      "fill_and_kill": Item(min=0, max=1),
      "disclosed_quantity": Item(min=0, max=MAX_DISCLOSED_QTY)
    }, count=MAX_TC_SIZE)
  }, count=MAX_TS_SIZE)
}, count=1)


x = chromosome_spec.decode(chromosome_spec.lowerbound())
print(x)

# class ProblemSpecification(ElementwiseProblem):
#   def __init__(self, chromosome_spec):
#     super().__init__(
#       n_var=278,
#       n_obj=2,
#       n_constr=0,
#       xl=np.array(chromosome_spec.lowerbound()),
#       xu=np.array(chromosome_spec.upperbound())
#     )
#     self.chromosome_spec = chromosome_spec

#   def _evaluate(self, x, out, *args, **kwargs):
#     test_suite = decoder.decode_ts(x)
#     du_coverage = 0
#     expression_coverage = 0
#     for tc in test_suite:
#       du_coverage += int(tc.traces)
#       expression_coverage += int(tc.structural_coverage.expression)

#     out["F"] = [-du_coverage, -expression_coverage]