import re
import subprocess
from dataclasses import dataclass, astuple

TMP_FILE_ADDR = "/tmp/wdajdjkposlf-nsga2-30-orders"
TRACE_CALC_ADDR = "./GetTCTraces --traces "
TRACE_FEDD_ADDR = "./GetTCTraces --trades "
COVERAGE_ADDR = "hpc report GetTCTraces"
RESET_COVERAGE = "rm GetTCTraces.tix"
MOVE_RESULTS = "mv run.out run/"
DATA_COVERAGE = "./DataCoverage"
WORKING_DIRECTORY = "."


@dataclass
class Order:
    order_id: ...
    broker_id: ...
    shareholder_id: ...
    price: ...
    qty: ...
    side: ...
    min_qty: ...
    fak: ...
    disclosed_qty: ...


class TestCase:
    def __init__(self, credits, shares, reference_price, ords, index):
        self.credits = credits
        self.shares = shares
        self.reference_price = reference_price
        self.ords = ords
        self.translated_orders = 0
        self.translated = self._translate()
        self._reset_expression_coverage()
        self.traces = self._calc_test_case_trace()
        self.structural_coverage = get_coverage()
        # self.test_case = self.gen_test_case_feed().split("\n")

    @staticmethod
    def _translate_order(order):
        orderType = "LimitOrder" if order.disclosed_qty == 0 else "IcebergOrder"
        return '{{"tag": "{orderType}", "oid": 0, "brid": {brid}, "shid": {shid}, "price": {price}, "quantity": {quantity} , "side": "{side}", "minQty": {minQty}, "fillAndKill": {fak}{icebergSpec} }}'.format(
            brid=order.broker_id,
            shid=order.shareholder_id,
            price=order.price,
            quantity=order.qty,
            side="Buy" if order.side else "Sell",
            minQty=order.min_qty,
            fak="true" if order.fak else "false",
            orderType=orderType,
            icebergSpec=', "disclosedQty": {disclosedQty}, "visibleQty": {disclosedQty}'.format(disclosedQty=order.disclosed_qty) if order.disclosed_qty > 0 else ""
        )

    @staticmethod
    def _translate_new_ord(order):
        return '{{"tag": "NewOrderRq", "order": {translatedOrder} }}'.format(
            translatedOrder=TestCase._translate_order(order)
        )

    @staticmethod
    def _translate_replace_ord(order, original_id):
        return '{{"tag": "ReplaceOrderRq", "oldOid": {oldOid}, "order": {translatedOrder} }}'.format(
            oldOid=original_id,
            translatedOrder=TestCase._translate_order(order)
        )

    @staticmethod
    def _translate_cancel_ord(order, original_id):
        return '{{"tag": "CancelOrderRq", "rqId": 0, "oldOid": {oldOid}, "oldSide": "{side}" }}'.format(
            oldOid=original_id,
            side="Buy" if order.side else "Sell"
        )

    @staticmethod
    def _translate_credit(broker, credit):
        # return "SetCreditRq\t%d\t%d" % (broker + 1, credit)
        return '{{"tag": "SetCreditRq", "broker": {brid}, "credit": {cr} }}'.format(
            brid=broker + 1,
            cr=credit
        )

    @staticmethod
    def _translate_share(shareholder, share):
        return '{{"tag": "SetOwnershipRq", "shareholder": {shid}, "shares": {sh} }}'.format(
            shid=shareholder + 1,
            sh=share
        )

    @staticmethod
    def _translate_reference_price(reference_price):
        return '{{"tag": "SetReferencePriceRq", "newReferencePrice": {rp} }}'.format(
            rp=reference_price
        )

    @staticmethod
    def _translate_static_price_band_upper_limit(limit):
        return '{{"tag": "SetStaticPriceBandUpperLimitRq", "newStaticPriceBandUpperLimit": {ul} }}'.format(
            ul=limit
        )

    @staticmethod
    def _translate_static_price_band_lower_limit(limit):
        return '{{"tag": "SetStaticPriceBandLowerLimitRq", "newStaticPriceBandLowerLimit": {ll} }}'.format(
            ll=limit
        )

    @staticmethod
    def _translate_tick_size(price):
        return '{{"tag": "SetTickSizeRq", "newTickSize": {ts} }}'.format(
            ts=price
        )

    @staticmethod
    def _translate_lot_size(qty):
        return '{{"tag": "SetLotSizeRq", "newLotSize": {ls} }}'.format(
            ls=qty
        )

    @staticmethod
    def _translate_ownership_upper_limit(limit):
        return '{{"tag": "SetOwnershipUpperLimitRq", "newOwnershipUpperLimit": {oul} }}'.format(
            oul=limit
        )

    @staticmethod
    def _translate_total_shares(shares):
        return '{{"tag": "SetTotalSharesRq", "newTotalShares": {ts} }}'.format(
            ts=shares
        )

    def _translate_ord(self, order):
        raw_original_id = order.order_id
        original_id = raw_original_id % 3
        if self.translated_orders:
            original_id %= self.translated_orders
        self.translated_orders += 1

        if raw_original_id % 3 == 0:
            return TestCase._translate_new_ord(order)
        elif raw_original_id % 3 == 1:
            return TestCase._translate_replace_ord(order, original_id)
        elif raw_original_id % 3 == 2:
            return TestCase._translate_cancel_ord(order, original_id)

    def _translate(self):
        # return "\n".join(sum([
        return "[" + ",".join(sum([
            [TestCase._translate_credit(broker, credit) for (broker, credit) in enumerate(self.credits)],
            [TestCase._translate_share(shareholder, share) for (shareholder, share) in enumerate(self.shares)],
            [TestCase._translate_reference_price(self.reference_price)],
            [TestCase._translate_static_price_band_upper_limit(0.9)],
            [TestCase._translate_static_price_band_lower_limit(0.9)],
            [TestCase._translate_tick_size(1)],
            [TestCase._translate_lot_size(1)],
            [TestCase._translate_ownership_upper_limit(0.2)],
            [TestCase._translate_total_shares(100)],
            [self._translate_ord(order) for order in self.ords],
        ], [])) + "]\n"

    # use this when you want to count the number of unique traces generated
    # def _calc_test_case_trace(self):
    #     with open(TMP_FILE_ADDR, 'w') as f:
    #         print(self.translated, file=f)
    #
    #     process = subprocess.Popen(TRACE_CALC_ADDR + TMP_FILE_ADDR, cwd=WORKING_DIRECTORY, shell=True,
    #                                stdout=subprocess.PIPE)
    #     output, error = process.communicate()
    #     return set(output.decode("utf-8").split())

    def _calc_test_case_trace(self):
        with open(TMP_FILE_ADDR, 'w') as f:
            print(self.translated, file=f)

        process = subprocess.Popen(TRACE_CALC_ADDR + TMP_FILE_ADDR, shell=True,
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        output, error = process.communicate()
        data_flow_coverage = [df for df in output.split(b' ') if df.find(b'DF') != -1 and b'tau' not in df]
        du_paths = 0
        credit_dict = {}
        ownership_dict = {}
        ob_dict = {}
        for item in data_flow_coverage:
            # print('ciandidate is : ' + str(item))
            if b'DF-D-credit' in item:
                id = item.split(b'-')[3].strip()
                credit_dict[id] = True
            elif b'DF-U-credit' in item:
                id = item.split(b'-')[3].strip()
                if id in credit_dict and credit_dict[id]:
                    credit_dict[id] = False
                    du_paths += 1
            elif b'DF-D-ownership' in item:
                id = item.split(b'-')[3].strip()
                ownership_dict[id] = True
            elif b'DF-U-ownership' in item:
                id = item.split(b'-')[3].strip()
                if id in ownership_dict and ownership_dict[id]:
                    ownership_dict[id] = False
                    du_paths += 1
            elif b'DF-D-ob' in item:
                id = item.split(b'-')[3].strip()
                ob_dict[id] = True
            elif b'DF-U-ob' in item:
                id = item.split(b'-')[3].strip()
                if id in ob_dict and ob_dict[id]:
                    ob_dict[id] = False
                    du_paths += 1

        # print("du_path count: " + str(du_paths))
        return du_paths

    @staticmethod
    def _reset_expression_coverage():
        process = subprocess.Popen(RESET_COVERAGE, cwd=WORKING_DIRECTORY, shell=True, stdout=subprocess.PIPE)
        output, error = process.communicate()
        if error:
            errors = open("errors.txt", "a")
            errors.write(str(error) + "\n")

    #   the usage of this function is not clear.
    def gen_test_case_feed(self, index=0):
        with open(TMP_FILE_ADDR, 'w') as f:
            print(self.translated, file=f)

        process = subprocess.Popen(TRACE_FEDD_ADDR.split() + [TMP_FILE_ADDR], stdout=subprocess.PIPE)
        output, error = process.communicate()
        return output.decode("utf-8")

    def __repr__(self):
        return self.translated + "\n" + str(self.traces)


class ArrayDecoder:
    def __init__(self, broker_numbers, shareholder_numbers, ord_encoded_size, max_tc_size, max_ts_size):
        self.broker_numbers = broker_numbers
        self.shareholder_numbers = shareholder_numbers
        self.ord_encoded_size = ord_encoded_size
        self.max_tc_size = max_tc_size
        self.max_ts_size = max_ts_size
        self.tc_encoded_size = 1 + broker_numbers + shareholder_numbers + 1 + max_tc_size * ord_encoded_size

    def is_order_valid(self, order):
        if (
                order.price == 0
                or order.qty == 0
                or order.min_qty > order.qty
                or order.disclosed_qty > order.qty
        ):
            return False
        if order.disclosed_qty > 0 and order.fak:
            return False
        return True

    def decode_tc(self, tc_encoded, index):
        credits = tc_encoded[:self.broker_numbers]
        shares = tc_encoded[self.broker_numbers:self.shareholder_numbers + self.broker_numbers]
        reference_price = tc_encoded[self.shareholder_numbers + self.broker_numbers]
        ords_encoded = tc_encoded[self.shareholder_numbers + self.broker_numbers + 1:]
        ords = []
        for j in range(self.max_tc_size):
            order = Order(*[int(spec)
                            for spec in ords_encoded[j * self.ord_encoded_size:(j + 1) * self.ord_encoded_size]])
            order.side = order.side == 1
            order.fak = order.fak == 1
            if not self.is_order_valid(order):
                continue
            ords.append(order)
        if len(ords) > 0:
            return TestCase(credits, shares, reference_price, ords, index)
        return None

    def decode_ts(self, ts_encoded):
        ts = []
        for i in range(self.max_ts_size):
            is_in_idx = i * self.tc_encoded_size
            ts_encoded[is_in_idx] = ts_encoded[is_in_idx] == 1
            if not ts_encoded[is_in_idx]:
                continue
            tc_encoded = ts_encoded[
                         i * self.tc_encoded_size + 1:(i + 1) * self.tc_encoded_size
                         ]
            tc = self.decode_tc(tc_encoded, i)
            if tc is not None:
                ts.append(tc)

        return ts


class Coverage:
    branch: ...
    expression: ...
    statement: ...


def get_coverage():
    coverage = Coverage()
    process = subprocess.Popen(COVERAGE_ADDR, cwd=WORKING_DIRECTORY, shell=True, stdout=subprocess.PIPE)
    output, error = process.communicate()
    bc = re.findall(r"(\d+)% boolean", str(output))
    coverage.branch = bc[0]
    ec = re.findall(r"(\d+)% expressions", str(output))
    coverage.expression = ec[0]
    sc = re.findall(r"(\d+)% alternatives", str(output))
    coverage.statement = sc[0]
    # print(vars(coverage).items())
    return coverage


def get_data_coverage():
    process = subprocess.Popen(DATA_COVERAGE, cwd=".", shell=True, stdout=subprocess.PIPE)
    output, error = process.communicate()


def gen_test_suite_feed(ts):
    # return "[\n" + ",".join(map(lambda tc: tc.gen_test_case_feed(), ts)) + "\n" + "]\n"
    return "\n".join([
        str(len(ts)),
        "".join(map(lambda tc: tc.gen_test_case_feed(), ts)),
    ])


def save_test_suite_feed(ts, addr):
    with open(addr, "w") as f:
        f.write(gen_test_suite_feed(ts))
