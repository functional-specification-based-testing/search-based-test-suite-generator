#!/usr/bin/env python3
import pathlib

import numpy as np
from pymoo.algorithms.moo.nsga2 import NSGA2
from pymoo.core.problem import ElementwiseProblem
from pymoo.factory import get_sampling, get_crossover, get_mutation
from pymoo.factory import get_termination
from pymoo.optimize import minimize

from haskell_adaptor import ArrayDecoder, save_test_suite_feed

MAX_PRICE = 4
MAX_QTY = 4
MAX_MODAL_QTY = 2
ORD_ENCODED_SIZE = 9
MAX_TC_SIZE = 30
MAX_TS_SIZE = 1
BROKER_NUMBERS = 3
SHAREHOLDER_NUMBERS = 3
MIN_CREDIT = 10
MAX_CREDIT = 50
MIN_SHARE = 2
MAX_SHARE = 15

upperbound = np.array \
        (
        (
                [1]
                + [MAX_CREDIT] * BROKER_NUMBERS
                + [MAX_SHARE] * SHAREHOLDER_NUMBERS
                + [MAX_PRICE]  # reference price
                + [
                    MAX_TC_SIZE * 3 - 1,  # order ID
                    BROKER_NUMBERS,  # broker ID
                    SHAREHOLDER_NUMBERS,  # shareholder ID
                    MAX_PRICE,  # price
                    MAX_QTY,  # quantity
                    1,  # side (is BUY)
                    MAX_MODAL_QTY,  # minimum quantity
                    1,  # FAK (is FAK)
                    MAX_MODAL_QTY,  # disclosed quantitys
                ] * MAX_TC_SIZE
        ) * MAX_TS_SIZE
    )

lowerbound = np.array \
        (
        (
                [0]
                + [MIN_CREDIT] * BROKER_NUMBERS
                + [MIN_SHARE] * SHAREHOLDER_NUMBERS
                + [0]  # reference price
                + [
                    0,  # order ID
                    1,  # broker ID
                    1,  # shareholder ID
                    0,  # price
                    0,  # quantity
                    0,  # side (is BUY)
                    0,  # minimum quantity
                    0,  # FAK (is FAK)
                    0,  # disclosed quantitys
                ] * MAX_TC_SIZE
        ) * MAX_TS_SIZE
    )

# print(lowerbound)


decoder = ArrayDecoder(BROKER_NUMBERS, SHAREHOLDER_NUMBERS, ORD_ENCODED_SIZE, MAX_TC_SIZE, MAX_TS_SIZE)


class ProblemSpecification(ElementwiseProblem):
    def __init__(self):
        super().__init__(
            n_var=278,
            n_obj=2,
            n_constr=0,
            xl=lowerbound,
            xu=upperbound
        )

    def _evaluate(self, x, out, *args, **kwargs):
        test_suite = decoder.decode_ts(x)
        du_coverage = 0
        expression_coverage = 0
        for tc in test_suite:
            # print('du : ' + str(tc.traces))
            # print('expression: ' + str(tc.structural_coverage.expression))
            du_coverage += int(tc.traces)
            expression_coverage += int(tc.structural_coverage.expression)

        out["F"] = [-du_coverage, -expression_coverage]

        #
        # isps = {}
        # for testcase in test_suite:
        #     test_case = Testcase()
        #     test_case.parse(testcase.test_case)
        #     isps = calculate_isp(test_case)
        # score = sum(1 for c in isps.values() if c)
        #
        # out["F"] = [-int(coverage.expression), -score]
        # out["G"] = [11 - score]

        # try:
        # traces = list(map(lambda tc: tc.traces, decoder.decode_ts(x)))
        # ts_size = len(traces)
        # print("##############################################################")
        # print(traces)
        # print("------------------------------------------------------------------------")

        # isp_dic = {}
        # for isp in isp_list:
        #     isp_dic[isp.__name__] = False
        #
        # test_suite = decoder.decode_ts(x)
        # for case in test_suite:
        #     testcase = case.gen_test_case_feed().split("\n")
        #     print(case.test_case)
        # print("---------------------------")
        # test_case = Testcase()
        # test_case.parse(case.test_case)
        # isps = check_all_isps(test_case)
        # for key, value in isp_dic.items():
        #     isp_dic[key] = isps[key] | value
        # score = sum(1 for c in isp_dic.values() if c)
        # print(score)

        # out["F"] = [-score]
        # print(score)

        # if ts_size == 0:
        #     out["F"] = [1, 1]
        # out["F"] = [1]
        # else:
        #     coverage = get_coverage()
        #     out["F"] = [-int(coverage.expression), -score]
        # out["F"] = [-int(coverage.expression)]
    # except BaseException as error:
    #     with open("run-temp.txt", "w") as file:
    #         file.write(", ".join(str(item) for item in x))
    #         file.write("-----------------------------------------------------------------------------------\n")
    #     print(error)


algorithm = NSGA2(
    pop_size=100,
    n_offsprings=100,
    sampling=get_sampling("int_random"),
    crossover=get_crossover("int_sbx", prob=0.5, eta=15),
    mutation=get_mutation("int_pm", eta=20),
    eliminate_duplicates=True
)
for iteration in range(20):
    termination = get_termination("n_gen", 200)
    res = minimize(ProblemSpecification(),
                   algorithm,
                   termination,
                   seed=iteration,
                   save_history=True,
                   verbose=True)
    folder_path = "nsga2-" + str(iteration) + "/"
    pathlib.Path(folder_path).mkdir(parents=True, exist_ok=True)
    for i in range(len(res.X)):
        print(str(i) + " -> " + str(res.F[i]))
    for i in range(len(res.X)):
        ts = decoder.decode_ts(res.X[i])
        print("\n\n".join(map(lambda tc: repr(tc), ts)))
        save_test_suite_feed(ts, folder_path + "nsga2-" + str(i) + ".out")
        print("---------------------------------------")
