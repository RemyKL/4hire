import json
from unittest.mock import patch, MagicMock
from django.test import SimpleTestCase, override_settings


@override_settings(GEOAPIFY_API_KEY='test-key')
class GeocodingTests(SimpleTestCase):
    def lookup(self, properties):
        from .geocoding import lookup
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({'features': [
            {'properties': properties, 'bbox': [-84.5, 33.6, -84.2, 33.9]}
        ]}).encode()
        with patch('accounts.geocoding.urlopen', return_value=response):
            return lookup('123 Test Street, Atlanta', 'address')

    def result(self, **overrides):
        value = {'lat':33.75, 'lon':-84.39, 'formatted':'123 Test Street, Atlanta',
                 'city':'Atlanta', 'country':'United States', 'street':'Test Street',
                 'housenumber':'123', 'result_type':'building',
                 'rank':{'confidence':1, 'match_type':'full_match'}}
        value.update(overrides)
        return value

    def test_only_full_confidence_building_address_is_accepted(self):
        from .geocoding import GeocodingError
        self.assertEqual(len(self.lookup(self.result())), 1)
        for changes in [{'result_type':'street'}, {'rank':{'confidence':0.9,'match_type':'full_match'}},
                        {'rank':{'confidence':1,'match_type':'match_by_city_or_disrict'}}, {'housenumber':''}, {'lat':float('nan')}]:
            with self.subTest(changes=changes), self.assertRaises(GeocodingError):
                self.lookup(self.result(**changes))

    def test_timeout_is_safe_and_no_key_does_not_call_provider(self):
        from .geocoding import lookup, GeocodingError
        with patch('accounts.geocoding.urlopen', side_effect=TimeoutError), self.assertRaises(GeocodingError):
            lookup('address', 'address')
        with override_settings(GEOAPIFY_API_KEY=''), patch('accounts.geocoding.urlopen') as request:
            with self.assertRaises(GeocodingError): lookup('address', 'address')
            request.assert_not_called()

    def test_city_fallback_cannot_be_saved_as_an_address(self):
        from .geocoding import GeocodingError
        with self.assertRaises(GeocodingError):
            self.lookup(self.result(result_type='city', housenumber='', street=''))

    def test_malformed_response_and_provider_error_are_reported_without_secrets(self):
        from urllib.error import HTTPError
        from .geocoding import lookup, GeocodingError
        for payload in [b'not-json', b'[]', b'{"features":null}', b'{"features":[null]}']:
            response=MagicMock()
            response.__enter__.return_value.read.return_value=payload
            with patch('accounts.geocoding.urlopen',return_value=response), self.assertRaises(GeocodingError):
                lookup('Private Address','address')
        with patch('accounts.geocoding.urlopen',side_effect=HTTPError('https://example.com/?apiKey=test-key',429,'quota',{},None)):
            try:
                lookup('Private Address','address')
            except GeocodingError as error:
                self.assertNotIn('test-key',str(error))
                self.assertNotIn('Private Address',str(error))
            else:
                self.fail('Provider failure should not be accepted')

    def test_complete_amenity_address_is_accepted_but_partial_place_is_not(self):
        from .geocoding import GeocodingError
        rank={'confidence':1,'confidence_city_level':1,'confidence_street_level':1,
              'confidence_building_level':1,'match_type':'inner_part'}
        self.assertEqual(len(self.lookup(self.result(result_type='amenity',rank=rank))),1)
        for changes in [{'confidence_building_level':0.9}, {'confidence_street_level':0.8},
                        {'match_type':'match_by_city_or_disrict'}, {'confidence':0.95}]:
            with self.subTest(changes=changes), self.assertRaises(GeocodingError):
                self.lookup(self.result(result_type='amenity',rank={**rank,**changes}))
        rank.pop('confidence_building_level')
        with self.assertRaises(GeocodingError):
            self.lookup(self.result(result_type='amenity',rank=rank))
