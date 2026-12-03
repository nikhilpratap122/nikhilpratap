from unittest.mock import MagicMock, patch

from bson import ObjectId
from django.core.exceptions import ImproperlyConfigured
from django.test import TestCase, override_settings
from pymongo.errors import ServerSelectionTimeoutError

from .mongodb import get_student_collection


class RegistrationViewTests(TestCase):
    def test_register_page_has_submit_button(self):
        response = self.client.get('/register/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'type="submit"')
        self.assertContains(response, 'Submit')

    @patch('a1.views.get_student_collection')
    def test_valid_registration_is_saved_to_mongodb(self, get_collection):
        response = self.client.post(
            '/register/',
            {
                'name': 'Nikhil',
                'roll_number': 'A123',
                'email': 'nikhil@example.com',
                'phone': '1234567890',
                'department': 'CSE',
                'semester': '1',
            },
        )

        self.assertRedirects(response, '/register/')
        get_collection.return_value.insert_one.assert_called_once_with(
            {
                'name': 'Nikhil',
                'roll_number': 'A123',
                'email': 'nikhil@example.com',
                'phone': '1234567890',
                'department': 'CSE',
                'semester': '1',
                'department_display': 'Computer Science and Engineering',
                'semester_display': '1st Semester',
            }
        )

    @patch('a1.views.get_student_collection')
    def test_full_name_with_spaces_is_accepted(self, get_collection):
        response = self.client.post(
            '/register/',
            {
                'name': 'nikhil kumar',
                'roll_number': 'A124',
                'email': 'nikhil.kumar@example.com',
                'phone': '9876543210',
                'department': 'ECE',
                'semester': '3',
            },
        )

        self.assertRedirects(response, '/register/')
        saved = get_collection.return_value.insert_one.call_args[0][0]
        self.assertEqual(saved['name'], 'Nikhil Kumar')

    @patch('a1.views.get_student_collection')
    def test_invalid_registration_is_not_saved(self, get_collection):
        response = self.client.post('/register/', {'name': '123'})
        self.assertEqual(response.status_code, 200)
        get_collection.assert_not_called()

    @patch('a1.views.get_student_collection')
    def test_mongodb_error_on_register_shows_friendly_message(self, get_collection):
        get_collection.return_value.insert_one.side_effect = ServerSelectionTimeoutError(
            'connection refused'
        )
        response = self.client.post(
            '/register/',
            {
                'name': 'Nikhil',
                'roll_number': 'A123',
                'email': 'nikhil@example.com',
                'phone': '1234567890',
                'department': 'CSE',
                'semester': '1',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Could not save student to MongoDB')


class StudentCrudViewTests(TestCase):
    def setUp(self):
        self.oid = ObjectId()
        self.sample_doc = {
            '_id': self.oid,
            'name': 'Nikhil Kumar',
            'roll_number': 'A123',
            'email': 'nikhil@example.com',
            'phone': '1234567890',
            'department': 'CSE',
            'semester': '1',
            'department_display': 'Computer Science and Engineering',
            'semester_display': '1st Semester',
        }

    @patch('a1.views.get_student_collection')
    def test_student_list_renders_students_and_filters_by_query(self, get_collection):
        other_doc = {
            '_id': ObjectId(),
            'name': 'Asha Verma',
            'roll_number': 'B200',
            'email': 'asha@example.com',
            'phone': '9876543210',
            'department': 'ME',
            'semester': '2',
            'department_display': 'Mechanical Engineering',
            'semester_display': '2nd Semester',
        }
        get_collection.return_value.find.return_value = [self.sample_doc, other_doc]

        response = self.client.get('/students/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Nikhil Kumar')
        self.assertContains(response, 'Asha Verma')

        filtered = self.client.get('/students/?q=asha')
        self.assertContains(filtered, 'Asha Verma')
        self.assertNotContains(filtered, 'Nikhil Kumar')

    @patch('a1.views.get_student_collection')
    def test_student_detail_view(self, get_collection):
        get_collection.return_value.find_one.return_value = self.sample_doc

        response = self.client.get(f'/students/{self.oid}/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Nikhil Kumar')
        self.assertContains(response, 'Computer Science and Engineering')
        get_collection.return_value.find_one.assert_called_once_with({'_id': self.oid})

    @patch('a1.views.get_student_collection')
    def test_invalid_student_id_redirects_to_list(self, get_collection):
        response = self.client.get('/students/not-an-object-id/', follow=True)
        self.assertRedirects(response, '/students/')
        self.assertContains(response, 'Invalid student ID.')
        get_collection.return_value.find_one.assert_not_called()

    @patch('a1.views.get_student_collection')
    def test_student_update_get_and_post(self, get_collection):
        get_collection.return_value.find_one.return_value = self.sample_doc

        get_response = self.client.get(f'/students/{self.oid}/edit/')
        self.assertEqual(get_response.status_code, 200)
        self.assertContains(get_response, 'Nikhil Kumar')

        post_response = self.client.post(
            f'/students/{self.oid}/edit/',
            {
                'name': 'Nikhil Sharma',
                'roll_number': 'A123',
                'email': 'nikhil@example.com',
                'phone': '1234567890',
                'department': 'EE',
                'semester': '4',
            },
        )
        self.assertRedirects(post_response, '/students/')
        get_collection.return_value.update_one.assert_called_once_with(
            {'_id': self.oid},
            {
                '$set': {
                    'name': 'Nikhil Sharma',
                    'roll_number': 'A123',
                    'email': 'nikhil@example.com',
                    'phone': '1234567890',
                    'department': 'EE',
                    'semester': '4',
                    'department_display': 'Electrical Engineering',
                    'semester_display': '4th Semester',
                }
            },
        )

    @patch('a1.views.get_student_collection')
    def test_student_delete_get_and_post(self, get_collection):
        get_collection.return_value.find_one.return_value = self.sample_doc
        get_collection.return_value.delete_one.return_value = MagicMock(deleted_count=1)

        confirm_response = self.client.get(f'/students/{self.oid}/delete/')
        self.assertEqual(confirm_response.status_code, 200)
        self.assertContains(confirm_response, 'Nikhil Kumar')

        delete_response = self.client.post(f'/students/{self.oid}/delete/')
        self.assertRedirects(delete_response, '/students/')
        get_collection.return_value.delete_one.assert_called_once_with({'_id': self.oid})


class MongoConfigTests(TestCase):
    @override_settings(MONGODB_URI='', MONGODB_DATABASE='p1')
    def test_missing_mongodb_uri_raises_improperly_configured(self):
        with self.assertRaises(ImproperlyConfigured):
            get_student_collection()

    @override_settings(MONGODB_URI='mongodb://localhost:27017/', MONGODB_DATABASE='')
    def test_missing_mongodb_database_raises_improperly_configured(self):
        with self.assertRaises(ImproperlyConfigured):
            get_student_collection()
