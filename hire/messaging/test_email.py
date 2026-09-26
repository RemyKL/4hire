from unittest import mock

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase

from accounts.models import JobSeekerProfile, RecruiterProfile, UserRole
from .models import EmailOutreach
from .views import DAILY_EMAIL_LIMIT


class EmailOutreachTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.recruiter = User.objects.create_user(username='recruiter', email='recruiter@company.example')
        cls.no_email_recruiter = User.objects.create_user(username='no_email_recruiter')
        cls.candidate = User.objects.create_user(username='candidate', email='candidate@personal.example')
        cls.no_email = User.objects.create_user(username='no_email')
        cls.hidden = User.objects.create_user(username='hidden', email='hidden@personal.example')
        for user in [cls.recruiter, cls.no_email_recruiter]:
            UserRole.objects.create(user=user, role=UserRole.Role.RECRUITER)
        for user in [cls.candidate, cls.no_email, cls.hidden]:
            UserRole.objects.create(user=user, role=UserRole.Role.JOB_SEEKER)
        RecruiterProfile.objects.create(user=cls.recruiter, company='Acme', job_title='Talent Lead')
        JobSeekerProfile.objects.create(user=cls.candidate, headline='Developer')
        JobSeekerProfile.objects.create(user=cls.no_email, headline='Designer')
        JobSeekerProfile.objects.create(user=cls.hidden, headline='Hidden', visible_to_recruiters=False)

    def send(self, candidate=None, subject='Backend role at Acme', body='Would you like to chat?'):
        return self.client.post(f'/messages/email/{(candidate or self.candidate).pk}/',
                                {'subject': subject, 'body': body})

    def test_recruiter_emails_candidate_without_seeing_their_address(self):
        self.client.force_login(self.recruiter)
        page = self.client.get(f'/messages/email/{self.candidate.pk}/')
        self.assertContains(page, 'Send email')
        self.assertNotContains(page, 'personal.example')

        response = self.send()
        self.assertRedirects(response, f'/people/{self.candidate.pk}/', fetch_redirect_response=False)
        self.assertEqual(len(mail.outbox), 1)
        sent = mail.outbox[0]
        self.assertEqual(sent.to, ['candidate@personal.example'])
        self.assertEqual(sent.reply_to, ['recruiter@company.example'])
        self.assertEqual(sent.subject, 'Backend role at Acme')
        self.assertIn('Would you like to chat?', sent.body)
        self.assertIn('Talent Lead at Acme', sent.body)
        outreach = EmailOutreach.objects.get()
        self.assertEqual((outreach.recruiter, outreach.candidate), (self.recruiter, self.candidate))

        profile = self.client.get(f'/people/{self.candidate.pk}/')
        self.assertContains(profile, 'Email sent to candidate')
        self.assertNotContains(profile, 'personal.example')

    def test_only_recruiters_can_email(self):
        self.client.force_login(self.no_email)
        self.assertEqual(self.send().status_code, 403)
        self.assertEqual(len(mail.outbox), 0)

    def test_hidden_candidates_and_recruiters_cannot_be_emailed(self):
        self.client.force_login(self.recruiter)
        for target in [self.hidden, self.no_email_recruiter]:
            with self.subTest(target=target.username):
                self.assertEqual(self.send(candidate=target).status_code, 404)
        self.assertEqual(len(mail.outbox), 0)

    def test_missing_emails_block_sending(self):
        self.client.force_login(self.recruiter)
        self.assertContains(self.send(candidate=self.no_email), 'has not added a contact email')
        self.client.force_login(self.no_email_recruiter)
        self.assertContains(self.send(), 'Add your contact email')
        self.assertEqual(len(mail.outbox), 0)
        self.assertFalse(EmailOutreach.objects.exists())

    def test_blank_fields_are_rejected(self):
        self.client.force_login(self.recruiter)
        response = self.send(subject=' ', body=' ')
        self.assertContains(response, 'Add a subject line.')
        self.assertContains(response, 'Write a message before sending.')
        self.assertEqual(len(mail.outbox), 0)

    def test_daily_limit(self):
        EmailOutreach.objects.bulk_create(
            EmailOutreach(recruiter=self.recruiter, candidate=self.candidate, subject='s', body='b')
            for _ in range(DAILY_EMAIL_LIMIT))
        self.client.force_login(self.recruiter)
        self.assertContains(self.send(), 'reached the limit')
        self.assertEqual(len(mail.outbox), 0)

    def test_delivery_failure_shows_error_and_records_nothing(self):
        self.client.force_login(self.recruiter)
        with mock.patch('messaging.views.EmailMessage.send', side_effect=OSError('down')), \
                self.assertLogs('messaging.views', 'ERROR'):
            response = self.send()
        self.assertContains(response, 'could not be sent')
        self.assertFalse(EmailOutreach.objects.exists())

    def test_email_links_only_for_candidates_with_email(self):
        self.client.force_login(self.recruiter)
        self.assertContains(self.client.get(f'/people/{self.candidate.pk}/'), f'/messages/email/{self.candidate.pk}/')
        self.assertContains(self.client.get('/candidates/'), f'/messages/email/{self.candidate.pk}/')
        self.assertNotContains(self.client.get(f'/people/{self.no_email.pk}/'), '/messages/email/')

    def test_users_manage_contact_email(self):
        self.client.force_login(self.no_email)
        self.assertRedirects(self.client.post('/profile/email/', {'email': 'new@personal.example'}),
                             '/profile/', fetch_redirect_response=False)
        self.no_email.refresh_from_db()
        self.assertEqual(self.no_email.email, 'new@personal.example')
        self.assertContains(self.client.post('/profile/email/', {'email': 'not-an-email'}), 'valid email')
