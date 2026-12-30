
import unittest
from mkdf.templates.factories.docker_factory import DockerComposeFactory

class TestEnvGeneration(unittest.TestCase):

    def test_mariadb_env(self):
        components = ['fastapi', 'mariadb']
        project_name = 'test-project'
        project_structure = DockerComposeFactory.create(components, project_name)
        env_content = project_structure['.env']
        self.assertIn('PROJECT_NAME=test-project', env_content)
        self.assertRegex(env_content, r'(?m)^MARIADB_ROOT_PASSWORD=(?!password$|rootpassword$|your-super-secret-key-here$)\S{20,}$')
        self.assertIn('MARIADB_DATABASE=dbname', env_content)
        self.assertIn('MARIADB_USER=user', env_content)
        self.assertRegex(env_content, r'(?m)^MARIADB_PASSWORD=(?!password$|rootpassword$|your-super-secret-key-here$)\S{20,}$')
        self.assertRegex(env_content, r'(?m)^SECRET_KEY=(?!password$|rootpassword$|your-super-secret-key-here$)\S{20,}$')
        self.assertIn('DEBUG=true', env_content)
        self.assertNotIn('POSTGRES_USER', env_content)
        self.assertNotIn('MYSQL_ROOT_PASSWORD', env_content)

    def test_postgresql_env(self):
        components = ['django', 'postgresql']
        project_name = 'test-project'
        project_structure = DockerComposeFactory.create(components, project_name)
        env_content = project_structure['.env']
        self.assertIn('PROJECT_NAME=test-project', env_content)
        self.assertIn('POSTGRES_USER=user', env_content)
        self.assertRegex(env_content, r'(?m)^POSTGRES_PASSWORD=(?!password$|rootpassword$|your-super-secret-key-here$)\S{20,}$')
        self.assertIn('POSTGRES_DB=dbname', env_content)
        self.assertRegex(env_content, r'(?m)^SECRET_KEY=(?!password$|rootpassword$|your-super-secret-key-here$)\S{20,}$')
        self.assertIn('DEBUG=true', env_content)
        self.assertNotIn('MARIADB_ROOT_PASSWORD', env_content)
        self.assertNotIn('MYSQL_ROOT_PASSWORD', env_content)

    def test_mysql_env(self):
        components = ['flask', 'mysql']
        project_name = 'test-project'
        project_structure = DockerComposeFactory.create(components, project_name)
        env_content = project_structure['.env']
        self.assertIn('PROJECT_NAME=test-project', env_content)
        self.assertRegex(env_content, r'(?m)^MYSQL_ROOT_PASSWORD=(?!password$|rootpassword$|your-super-secret-key-here$)\S{20,}$')
        self.assertIn('MYSQL_DATABASE=dbname', env_content)
        self.assertIn('MYSQL_USER=user', env_content)
        self.assertRegex(env_content, r'(?m)^MYSQL_PASSWORD=(?!password$|rootpassword$|your-super-secret-key-here$)\S{20,}$')
        self.assertRegex(env_content, r'(?m)^SECRET_KEY=(?!password$|rootpassword$|your-super-secret-key-here$)\S{20,}$')
        self.assertIn('DEBUG=true', env_content)
        self.assertNotIn('POSTGRES_USER', env_content)
        self.assertNotIn('MARIADB_ROOT_PASSWORD', env_content)

    def test_mongodb_env(self):
        components = ['express', 'mongodb']
        project_name = 'test-project'
        project_structure = DockerComposeFactory.create(components, project_name)
        env_content = project_structure['.env']
        self.assertIn('PROJECT_NAME=test-project', env_content)
        self.assertIn('MONGO_INITDB_ROOT_USERNAME=user', env_content)
        self.assertRegex(env_content, r'(?m)^MONGO_INITDB_ROOT_PASSWORD=(?!password$|rootpassword$|your-super-secret-key-here$)\S{20,}$')
        self.assertIn('MONGO_INITDB_DATABASE=dbname', env_content)
        self.assertRegex(env_content, r'(?m)^SECRET_KEY=(?!password$|rootpassword$|your-super-secret-key-here$)\S{20,}$')
        self.assertIn('DEBUG=true', env_content)
        self.assertNotIn('POSTGRES_USER', env_content)
        self.assertNotIn('MYSQL_ROOT_PASSWORD', env_content)
        self.assertNotIn('MARIADB_ROOT_PASSWORD', env_content)

if __name__ == '__main__':
    unittest.main()
