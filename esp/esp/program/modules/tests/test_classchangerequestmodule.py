from esp.program.models import RegistrationType, StudentRegistration
from esp.program.modules.tests.support import ModuleHandlerTestMixin
from esp.program.tests import ProgramFrameworkTest, make_student_lottery_optional


class ClassChangeRequestTest(ModuleHandlerTestMixin, ProgramFrameworkTest):
    def setUp(self):
        make_student_lottery_optional()
        super().setUp()
        self.add_user_profiles()
        self.schedule_randomly()
        student = self.login_as('student')
        relationship, _ = RegistrationType.objects.get_or_create(
            name='Request', defaults={'category': 'student'}
        )
        self.existing = StudentRegistration.objects.create(
            user=student, section=self.program.sections().first(), relationship=relationship
        )
        self.url = self.get_module_url('learn', 'classchangerequest')
        self.choices = {
            'timeslot_%d' % i: '0' for i, _ in enumerate(self.program.getTimeSlots(), 1)
        }

    def test_invalid_choice_preserves_existing_request(self):
        self.choices['timeslot_1'] = 'unknown'
        response = self.client.post(self.url, self.choices)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].has_error('timeslot_1', 'invalid_choice'))
        self.assertTrue(StudentRegistration.valid_objects().filter(pk=self.existing.pk).exists())

    def test_valid_submission_can_clear_existing_request(self):
        response = self.client.post(self.url, self.choices)

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.endswith('/?success'))
        self.assertFalse(StudentRegistration.valid_objects().filter(pk=self.existing.pk).exists())

    def test_empty_post_shows_errors_even_with_success_query(self):
        response = self.client.post(self.url + '?success', {})

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].has_error('timeslot_1', 'required'))
        self.assertContains(response, 'This field is required.')
        self.assertTrue(StudentRegistration.valid_objects().filter(pk=self.existing.pk).exists())
