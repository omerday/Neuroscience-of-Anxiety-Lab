package com.neuroscienceanxietylab.doorstask.navigation

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import com.neuroscienceanxietylab.doorstask.ui.screens.DoorTrialScreen
import com.neuroscienceanxietylab.doorstask.ui.screens.InstructionScreen
import com.neuroscienceanxietylab.doorstask.ui.screens.LoginScreen
import com.neuroscienceanxietylab.doorstask.ui.screens.OpeningScreen
import com.neuroscienceanxietylab.doorstask.ui.screens.RegistrationScreen
import com.neuroscienceanxietylab.doorstask.ui.screens.SummaryScreen
import com.neuroscienceanxietylab.doorstask.ui.screens.VASScreen
import com.neuroscienceanxietylab.doorstask.viewmodel.AuthViewModel
import com.neuroscienceanxietylab.doorstask.viewmodel.AuthState
import com.neuroscienceanxietylab.doorstask.viewmodel.DoorTaskViewModel
import com.neuroscienceanxietylab.doorstask.viewmodel.TaskPhase

object AuthRoutes {
    const val LOGIN = "login"
    const val REGISTER = "register"
}

@Composable
fun AppNavigator(
    authViewModel: AuthViewModel = viewModel(),
    doorTaskViewModel: DoorTaskViewModel = viewModel()
) {
    val authState by authViewModel.authState.collectAsState()
    val taskState by doorTaskViewModel.uiState.collectAsState()
    var showWelcome by remember { mutableStateOf(true) }

    // This effect will run whenever the authState changes.
    LaunchedEffect(authState) {
        if (authState is AuthState.Authenticated) {
            showWelcome = true
            // Once authenticated, trigger the remote config load.
            doorTaskViewModel.loadRemoteConfig()
        }
    }

    when (authState) {
        is AuthState.Authenticated -> {
            if (showWelcome) {
                OpeningScreen(
                    onRunTaskClick = {
                        showWelcome = false
                        doorTaskViewModel.startTaskWithoutInstructions()
                    },
                    onRepeatInstructionsClick = {
                        showWelcome = false
                        doorTaskViewModel.repeatInstructions()
                    },
                    onLogoutClick = {
                        showWelcome = false
                        authViewModel.signOut()
                    }
                )
            } else {
                // Once past the welcome screen, show the main task flow based on its phase
                when (taskState.phase) {
                    TaskPhase.LOADING -> {
                        Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                            CircularProgressIndicator()
                        }
                    }
                    TaskPhase.INSTRUCTIONS -> InstructionScreen(doorTaskViewModel)
                    TaskPhase.TRIAL -> DoorTrialScreen(doorTaskViewModel)
                    TaskPhase.VAS_PRE, TaskPhase.VAS_MID, TaskPhase.VAS_POST -> VASScreen(doorTaskViewModel)
                    TaskPhase.SUMMARY -> SummaryScreen(doorTaskViewModel)
                }
            }
        }
        else -> {
            // If not authenticated (Unauthenticated, Loading, or Error), keep the NavHost mounted
            // so the user stays on the current screen, retains typed input, and sees any error message.
            val navController = rememberNavController()
            val isLoading = authState is AuthState.Loading
            val errorMessage = (authState as? AuthState.Error)?.message

            NavHost(navController = navController, startDestination = AuthRoutes.LOGIN) {
                composable(AuthRoutes.LOGIN) {
                    LoginScreen(
                        onLoginClick = { email, password -> authViewModel.login(email, password) },
                        onNavigateToRegister = {
                            authViewModel.clearError()
                            navController.navigate(AuthRoutes.REGISTER)
                        },
                        isLoading = isLoading,
                        errorMessage = errorMessage
                    )
                }
                composable(AuthRoutes.REGISTER) {
                    RegistrationScreen(
                        onRegisterClick = { email, password -> authViewModel.signUp(email, password) },
                        onNavigateToLogin = {
                            authViewModel.clearError()
                            navController.popBackStack()
                        },
                        isLoading = isLoading,
                        errorMessage = errorMessage
                    )
                }
            }
        }
    }
}