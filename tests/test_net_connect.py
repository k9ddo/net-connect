import unittest
from src.linkedin import build_connection_payload, extract_balanced_payloads, filter_profiles
from src.setup_env import parse_cookie_input


class NetConnectTests(unittest.TestCase):
    def test_parse_cookie_input_from_curl(self):
        curl = "curl 'https://www.linkedin.com/mynetwork/' -H 'cookie: JSESSIONID=\"ajax:123\"; li_at=abc_token; timezone=Asia/Karachi'"
        parsed = parse_cookie_input(curl)
        self.assertEqual(parsed["JSESSIONID"], "ajax:123")
        self.assertEqual(parsed["LI_AT"], "abc_token")
        self.assertEqual(parsed["TIMEZONE"], "Asia/Karachi")

    def test_parse_cookie_input_from_windows_cmd_curl(self):
        cmd_curl = (
            'curl ^"https://www.linkedin.com/mynetwork/^" ^\n'
            '  -b ^"bcookie=^\\^"v=2^&dummy^\\^"; JSESSIONID=^\\^"ajax:999^\\^"; li_at=dummy_li_at; timezone=Asia/Karachi^"'
        )
        parsed = parse_cookie_input(cmd_curl)
        self.assertEqual(parsed["JSESSIONID"], "ajax:999")
        self.assertEqual(parsed["LI_AT"], "dummy_li_at")
        self.assertEqual(parsed["TIMEZONE"], "Asia/Karachi")

    def test_extract_balanced_payloads_and_filter(self):
        sample = (
            '["data",{"payload":{"inviteeUrn":{"memberId":"1142411684"},"nonIterableProfileId":"1",'
            '"renderMode":"IconAndText","firstName":"Ada","lastName":"Lovelace","isDisabled":{"key":"d1","namespace":null},'
            '"connectionState":{"key":"c1","namespace":null},"occupation":"Design Engineer","nested":{"a":1}}}]'
        )
        items = extract_balanced_payloads(sample)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["firstName"], "Ada")
        self.assertEqual(len(filter_profiles(items, ["engineer"])), 1)
        self.assertEqual(len(filter_profiles(items, ["recruiter"])), 0)
        payload = build_connection_payload(items[0])
        actions = payload["serverRequest"]["onClientRequestFailureAction"]["actions"]
        self.assertEqual(actions[0]["state"]["key"]["value"]["id"], "c1")
        self.assertEqual(actions[1]["state"]["key"]["value"]["id"], "d1")

    def test_build_connection_payload_has_two_distinct_set_state_actions(self):
        prof = {
            "inviteeUrn": "urn:li:fsd_profile:1",
            "nonIterableProfileId": "1",
            "renderMode": "CARD",
            "firstName": "Ada",
            "lastName": "Lovelace",
            "isDisabled": "d1",
            "connectionState": "c1",
        }
        payload = build_connection_payload(prof)
        actions = payload["serverRequest"]["onClientRequestFailureAction"]["actions"]
        self.assertEqual(len(actions), 2)
        self.assertEqual(actions[0]["value"]["stringValue"], "Connect")
        self.assertEqual(actions[1]["value"]["booleanValue"], False)


if __name__ == "__main__":
    unittest.main()
