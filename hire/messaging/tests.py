from django.contrib.auth import get_user_model
from django.test import TestCase

from accounts.models import JobSeekerProfile, UserRole
from .models import Conversation, Message


class MessagingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.recruiter = User.objects.create_user(username='recruiter', email='r@private.example')
        cls.other_recruiter = User.objects.create_user(username='other_recruiter')
        cls.candidate = User.objects.create_user(username='candidate', email='c@private.example')
        cls.hidden = User.objects.create_user(username='hidden')
        cls.outsider = User.objects.create_user(username='outsider')
        for user in [cls.recruiter, cls.other_recruiter]:
            UserRole.objects.create(user=user, role=UserRole.Role.RECRUITER)
        for user in [cls.candidate, cls.hidden, cls.outsider]:
            UserRole.objects.create(user=user, role=UserRole.Role.JOB_SEEKER)
        JobSeekerProfile.objects.create(user=cls.candidate, headline='Developer')
        JobSeekerProfile.objects.create(user=cls.hidden, headline='Hidden', visible_to_recruiters=False)
        JobSeekerProfile.objects.create(user=cls.outsider, headline='Outsider')

    def start(self, candidate=None, body='Hello, interested in a role?'):
        return self.client.post(f'/messages/new/{(candidate or self.candidate).pk}/', {'body': body})

    def test_anonymous_users_redirect_to_login(self):
        for path in ['/messages/', f'/messages/new/{self.candidate.pk}/', '/messages/1/']:
            with self.subTest(path=path):
                self.assertIn('/login/?next=', self.client.get(path).url)

    def test_recruiter_starts_conversation_and_candidate_replies(self):
        self.client.force_login(self.recruiter)
        response = self.start()
        conversation = Conversation.objects.get()
        self.assertRedirects(response, f'/messages/{conversation.pk}/')
        self.assertEqual((conversation.recruiter, conversation.candidate), (self.recruiter, self.candidate))

        self.client.force_login(self.candidate)
        self.assertContains(self.client.get('/messages/'), '1 unread')
        thread = self.client.get(f'/messages/{conversation.pk}/')
        self.assertContains(thread, 'Hello, interested in a role?')
        self.assertNotContains(thread, 'private.example')
        self.assertFalse(Message.objects.filter(read_at=None).exists())
        self.client.post(f'/messages/{conversation.pk}/', {'body': 'Yes, tell me more.'})
        self.assertEqual(conversation.messages.last().sender, self.candidate)

        self.client.force_login(self.recruiter)
        self.assertContains(self.client.get('/messages/'), 'Yes, tell me more.')

    def test_second_start_reuses_existing_conversation(self):
        self.client.force_login(self.recruiter)
        self.start()
        conversation = Conversation.objects.get()
        self.assertRedirects(self.client.get(f'/messages/new/{self.candidate.pk}/'),
                             f'/messages/{conversation.pk}/')
        self.start(body='Again')
        self.assertEqual(Conversation.objects.count(), 1)

    def test_only_recruiters_can_start_conversations(self):
        self.client.force_login(self.outsider)
        self.assertEqual(self.start().status_code, 403)
        self.assertFalse(Conversation.objects.exists())

    def test_hidden_candidates_and_recruiters_cannot_be_contacted(self):
        self.client.force_login(self.recruiter)
        for target in [self.hidden, self.other_recruiter]:
            with self.subTest(target=target.username):
                self.assertEqual(self.start(candidate=target).status_code, 404)
        self.assertFalse(Conversation.objects.exists())

    def test_non_participants_cannot_read_or_post(self):
        self.client.force_login(self.recruiter)
        self.start()
        conversation = Conversation.objects.get()
        for user in [self.outsider, self.other_recruiter]:
            self.client.force_login(user)
            with self.subTest(user=user.username):
                self.assertEqual(self.client.get(f'/messages/{conversation.pk}/').status_code, 404)
                self.assertEqual(self.client.post(f'/messages/{conversation.pk}/', {'body': 'x'}).status_code, 404)
                self.assertNotContains(self.client.get('/messages/'), 'interested in a role')
        self.assertEqual(Message.objects.count(), 1)

    def test_blank_messages_are_rejected(self):
        self.client.force_login(self.recruiter)
        response = self.start(body='   ')
        self.assertContains(response, 'Write a message before sending.')
        self.assertFalse(Conversation.objects.exists())

    def test_message_links_and_nav_badge(self):
        self.client.force_login(self.recruiter)
        self.assertContains(self.client.get(f'/people/{self.candidate.pk}/'),
                            f'/messages/new/{self.candidate.pk}/')
        self.assertContains(self.client.get('/candidates/'), f'/messages/new/{self.candidate.pk}/')
        self.start()
        self.client.force_login(self.candidate)
        self.assertContains(self.client.get('/jobs/'), 'class="unread-badge">1')
        self.assertNotContains(self.client.get(f'/people/{self.recruiter.pk}/'), '/messages/new/')
